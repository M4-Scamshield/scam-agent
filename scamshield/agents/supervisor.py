"""기존 통화 그래프 위의 Jev Supervisor. 저장은 호출자(서버)가 맡는다."""

from copy import deepcopy
from hashlib import sha256
import json
import logging
from math import isfinite
from threading import Lock
import time

from langgraph.graph import END, START, StateGraph
from pydantic import TypeAdapter, ValidationError

from scamshield.agents.call_agent import CallPipeline, build_pipeline
from scamshield.agents.interfaces import Supervisor, URLAnalyst
from scamshield.state import (
    AnalysisProgress, ChatMessage, ChatReceipt, JevDecision, NewLine, PipelineError, ProgressCallback,
    LookupAnalysis, SupervisorInput, SupervisorMemory, SupervisorOutcome, SupervisorState, URLAnalysis,
)
from scamshield.agents.url_agent import (
    JUDGMENTS, OfflineURLAnalyst, extract_numbers, extract_urls, failed_lookup, failed_number, has_non_lookup_text,
)

_CHAT = TypeAdapter(list[ChatMessage])
_LINES = TypeAdapter(list[NewLine])
_HISTORY = TypeAdapter(list[str | NewLine])
logger = logging.getLogger("scamshield")


def _lookup_targets(text: str) -> list[dict]:
    return [{"type": "url", "value": url} for url in extract_urls(text)] + extract_numbers(text)


def _cached(memory: dict, item: dict) -> dict | None:
    if item["type"] == "url":
        return memory["url_cache"].get(item["value"])
    return memory["lookup_cache"].get(f"{item['type']}:{item['value']}")


def _fingerprint(message: dict) -> str:
    raw = json.dumps(message, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode("utf-8")).hexdigest()


class OfflineSupervisor:
    """명시적인 offline 대역. URL·번호를 뺀 텍스트가 있으면 통화 분석도 요청한다."""

    def route_input(self, transcript: list[str], chat: list[dict], pending_lookups: list[dict]) -> dict:
        call = bool(transcript)
        for message in chat:
            # 조회 값만 있는 입력은 조회 agent만 호출한다. 일반 채팅은 기존 통화 agent로 보낸다.
            call = call or has_non_lookup_text(message["text"])
        return {
            key: {"verdict": "Yes" if hit else "No", "probability": 0.9 if hit else 0.1}
            for key, hit in (("call", call), ("lookup", bool(pending_lookups)))
        }


def build_supervisor_graph(call_pipeline: CallPipeline, supervisor: Supervisor, url_analyst: URLAnalyst):
    def update_context(state: SupervisorState) -> dict:
        try:
            history = _HISTORY.validate_python(state["history"])
            new_lines = [line.model_dump() for line in _LINES.validate_python(state["new_lines"])]
            chat = [message.model_dump() for message in _CHAT.validate_python(state["chat"])]
            memory = SupervisorMemory.model_validate(state["memory"] or {}).model_dump(mode="json")
            now = float(state["now"])
            if not isfinite(now) or any(not line["text"].strip() for line in new_lines):
                raise ValueError("invalid input")
            unique = {}
            for message in chat:
                mid, fingerprint = message["id"], _fingerprint(message)
                previous = memory["chat_receipts"].get(mid)
                if (mid in unique and unique[mid] != message) or (previous and previous["fingerprint"] != fingerprint):
                    raise ValueError("message ID reused with different content")
                unique[mid] = message
                if previous is None:
                    memory["chat_receipts"][mid] = ChatReceipt(fingerprint=fingerprint).model_dump()
            chat = list(unique.values())
            call_chat = [message for message in chat if not memory["chat_receipts"][message["id"]]["call_done"]]
            seqs = [line["seq"] for line in new_lines] + [message["seq"] for message in call_chat]
            if len(set(seqs)) != len(seqs):
                raise ValueError("new input seq must be unique")
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise PipelineError("input", "INVALID_INPUT", "입력·state 형식 또는 채팅 ID·seq가 잘못되었습니다.") from exc
        # 만료된 실제 조회와 이전 live state의 Mock은 새 채팅에서 재사용하지 않는다.
        live = not (getattr(url_analyst, "is_mock", False) is True)
        memory["url_cache"] = {
            url: item for url, item in memory["url_cache"].items()
            if (not live or not item["tool"]["is_mock"])
            and (item["tool"].get("cache_expires_at", float("inf")) > time.time())
            and (item["tool"]["is_mock"] or "cache_expires_at" in item["tool"])
        }
        # urls_done은 메시지의 URL·번호 조회가 모두 끝났다는 뜻이다.
        chat_lookups = {
            message["id"]: _lookup_targets(message["text"])
            for message in chat if not memory["chat_receipts"][message["id"]]["urls_done"]
        }
        pending = []
        for item in (item for items in chat_lookups.values() for item in items):
            if item not in pending and _cached(memory, item) is None:
                pending.append(item)
        if state.get("on_progress"):
            state["on_progress"](AnalysisProgress(status="analyzing", seqs=seqs))
        return {
            "history": history, "new_lines": new_lines, "chat": chat, "memory": memory, "now": now,
            "call_chat": call_chat, "chat_lookups": chat_lookups, "pending_lookups": pending,
            "routes": [], "call": None, "url_analyses": [], "lookup_analyses": [], "appended_lines": [],
        }

    def supervise(state: SupervisorState) -> dict:
        if not state["new_lines"] and not state["call_chat"] and not state["pending_lookups"]:
            return {"routes": []}
        try:
            raw = supervisor.route_input(
                [line["text"] for line in state["new_lines"]],
                deepcopy(state["call_chat"]), deepcopy(state["pending_lookups"]),
            )
            decisions = {key: JevDecision.model_validate(raw[key]).model_dump() for key in ("call", "lookup")}
        except PipelineError:
            raise
        except (KeyError, TypeError, ValidationError) as exc:
            raise PipelineError("supervisor", "INVALID_OUTPUT", "Supervisor 라우팅 응답이 잘못되었습니다.") from exc
        except Exception as exc:
            raise PipelineError("supervisor", "CALL_FAILED", "Supervisor 호출에 실패했습니다.") from exc
        call = decisions["call"]["verdict"] == "Yes"
        lookup = decisions["lookup"]["verdict"] == "Yes"
        # 잘못된 모델 라우팅으로 새 입력을 조용히 버리지 않는다.
        plain_chat = any(not _lookup_targets(message["text"]) for message in state["call_chat"])
        if ((state["new_lines"] or plain_chat) and not call) or lookup != bool(state["pending_lookups"]):
            raise PipelineError("supervisor", "INVALID_OUTPUT", "Supervisor가 필요한 입력 경로를 누락했습니다.")
        if call and not (state["new_lines"] or state["call_chat"]):
            raise PipelineError("supervisor", "INVALID_OUTPUT", "통화 분석할 새 입력이 없습니다.")
        return {"decisions": decisions, "routes": [name for name, hit in (("call", call), ("lookup", lookup)) if hit]}

    def analyze_call(state: SupervisorState) -> dict:
        lines = list(state["new_lines"]) + [
            {"seq": message["seq"], "text": "[사용자 입력] " + message["text"]}
            for message in state["call_chat"]
        ]
        lines.sort(key=lambda line: line["seq"])
        def forward(event):
            if event.status == "analyzing" and state.get("on_progress"):
                state["on_progress"](event)
        outcome = call_pipeline.analyze(state["history"], lines, state["memory"]["call_state"], state["now"], on_progress=forward)
        memory = deepcopy(state["memory"])
        memory["call_state"] = outcome.state
        return {"memory": memory, "call": outcome.model_dump(), "appended_lines": lines}

    def analyze_url(url: str) -> dict:
        try:
            result = URLAnalysis.model_validate(url_analyst.analyze_url(url))
            if result.url != url:
                raise ValueError("unexpected URL")
            # 도구 근거와 모델 판정의 일치를 강제한다.
            if result.judgment != JUDGMENTS[result.tool.status]:
                raise ValueError("unverified judgment")
        except PipelineError:
            raise
        except Exception:
            result = URLAnalysis.model_validate(failed_lookup(url, is_mock=(getattr(url_analyst, "is_mock", False) is True)))
        return result.model_dump()

    def analyze_number(kind: str, value: str) -> dict:
        try:
            result = LookupAnalysis.model_validate(url_analyst.analyze_number(kind, value))
            if (result.type, result.value) != (kind, value):
                raise ValueError("unexpected value")
            if result.judgment != JUDGMENTS[result.tool.status]:
                raise ValueError("unverified judgment")
        except PipelineError:
            raise
        except Exception:
            result = LookupAnalysis.model_validate(failed_number(kind, value))
        return result.model_dump()

    def analyze_lookups(state: SupervisorState) -> dict:
        memory = deepcopy(state["memory"])
        urls, numbers = [], []
        for target in state["pending_lookups"]:
            kind, value = target["type"], target["value"]
            if kind == "url":
                item = analyze_url(value)
                urls.append(item)
                if item["judgment"] != "error":
                    memory["url_cache"][value] = item
            else:
                item = analyze_number(kind, value)
                numbers.append(item)
                if item["judgment"] != "error":
                    memory["lookup_cache"][f"{kind}:{value}"] = item
        return {"memory": memory, "url_analyses": urls, "lookup_analyses": numbers}

    def finalize(state: SupervisorState) -> dict:
        memory = deepcopy(state["memory"])
        for message in state["chat"]:
            receipt = memory["chat_receipts"][message["id"]]
            receipt["call_done"] = True  # 호출 성공 또는 Supervisor가 URL 전용으로 분류
            if message["id"] in state["chat_lookups"]:
                receipt["urls_done"] = all(_cached(memory, item) is not None for item in state["chat_lookups"][message["id"]])
        # 새 채팅이 이미 조회한 값을 담으면 결과를 재사용한다. 완료한 채팅 재전송에는 내보내지 않는다.
        results = {item["url"]: item for item in state["url_analyses"]}
        numbers = {f"{item['type']}:{item['value']}": item for item in state["lookup_analyses"]}
        for items in state["chat_lookups"].values():
            for item in items:
                cached = _cached(memory, item)
                if cached is None:
                    continue
                if item["type"] == "url":
                    results[item["value"]] = cached
                else:
                    numbers[f"{item['type']}:{item['value']}"] = cached
        failures = list(memory["call_state"]["failures"].values())
        analysis_status = "failed" if failures else "completed"
        if state.get("on_progress"):
            state["on_progress"](AnalysisProgress(status=analysis_status, failures=failures, seqs=[line["seq"] for line in state["appended_lines"]]))
        return {"outcome": {
            "call": state["call"], "url_analyses": list(results.values()),
            "lookup_analyses": list(numbers.values()), "routes": state["routes"],
            "appended_lines": state["appended_lines"], "state": memory,
            "analysis_status": analysis_status, "failures": failures,
        }}

    builder = StateGraph(SupervisorState, input_schema=SupervisorInput)
    for name, node in (("update_context", update_context), ("supervisor", supervise), ("call_agent", analyze_call), ("lookup_agent", analyze_lookups), ("finalize", finalize)):
        builder.add_node(name, node)
    builder.add_edge(START, "update_context")
    builder.add_edge("update_context", "supervisor")
    builder.add_conditional_edges("supervisor", lambda state: "call" if "call" in state["routes"] else "lookup" if "lookup" in state["routes"] else "done", {"call": "call_agent", "lookup": "lookup_agent", "done": "finalize"})
    builder.add_conditional_edges("call_agent", lambda state: "lookup" if "lookup" in state["routes"] else "done", {"lookup": "lookup_agent", "done": "finalize"})
    builder.add_edge("lookup_agent", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


class SupervisorPipeline:
    def __init__(self, call_pipeline: CallPipeline, supervisor: Supervisor, url_analyst: URLAnalyst):
        self.graph = build_supervisor_graph(call_pipeline, supervisor, url_analyst)

    def analyze(self, history: list[str | NewLine], new_lines: list[NewLine], state: dict | None, now: float, *, chat: list[ChatMessage] | None = None, on_progress: ProgressCallback | None = None) -> SupervisorOutcome:
        lock = Lock()
        def emit(event):
            if on_progress:
                with lock:
                    try:
                        on_progress(event.model_copy(deep=True))
                    except Exception:
                        logger.warning("analysis progress delivery failed")
        try:
            result = self.graph.invoke({"history": history, "new_lines": new_lines, "chat": [] if chat is None else chat, "memory": state, "now": now, "on_progress": emit})
        except PipelineError:
            emit(AnalysisProgress(status="failed"))
            raise
        return SupervisorOutcome.model_validate(result["outcome"])


def build_supervisor_pipeline(offline: bool = False) -> SupervisorPipeline:
    call = build_pipeline(offline=offline)
    if offline:
        return SupervisorPipeline(call, OfflineSupervisor(), OfflineURLAnalyst())
    from scamshield.agents.jev_agent import JevClient
    from scamshield.agents.url_agent import HaikuURLAnalyst

    return SupervisorPipeline(call, JevClient.from_env(), HaikuURLAnalyst.from_env())
