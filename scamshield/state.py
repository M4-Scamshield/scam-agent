from typing import Annotated, Callable, Literal, NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer

StateCode = Literal["F1", "F2", "F3", "F4", "F5", "F6"]
LineNumber = Annotated[int, Field(gt=0, strict=True)]


class JevDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    verdict: Literal["Yes", "No"]
    # Always P(Yes), including when verdict is No.
    probability: float = Field(ge=0, le=1, allow_inf_nan=False)


class NewLine(BaseModel):
    seq: int = Field(ge=1, strict=True)
    # "[화자] 발화"
    text: str = Field(min_length=1)


class ToolRecord(BaseModel):
    name: str
    status: Literal["flagged", "not_found", "error"]
    evidence_lines: list[LineNumber] = []


def _none_to_empty(value):
    return "" if value is None else value


class CallContext(BaseModel):
    purpose: str = ""
    claimed_identity: str = ""

    _empty = field_validator("purpose", "claimed_identity", mode="before")(_none_to_empty)


class StateJudgment(BaseModel):
    """상태별 Haiku 출력. tools는 Haiku가 부른 tool의 결과 상태다(입력값은 남기지 않는다)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    judgment: Literal["risky", "within_normal", "uncertain"]
    absolute_line: bool = False
    reason: str = Field(min_length=1)
    response: str = ""
    actions: list[str] = []
    call_context: CallContext = CallContext()
    tools: list[ToolRecord] = []
    evidence_lines: list[LineNumber] = []
    context_lines: list[LineNumber] = []

    # 저노력 Haiku가 null이나 객체 항목을 내도 그 상태를 버리지 않는다.
    _empty = field_validator("response", mode="before")(_none_to_empty)

    @field_validator("call_context", mode="before")
    @classmethod
    def _context(cls, value):
        return {} if value is None else value

    @field_validator("actions", mode="before")
    @classmethod
    def _actions(cls, value):
        return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


class StateAnalysis(BaseModel):
    """이번 요청에서 부른 상태의 보정 후 판단."""

    state: str
    judgment: Literal["risky", "within_normal", "uncertain"]
    # 보정 전 Haiku 판단과 보정 이유("absolute_line", "tool_flagged")
    model_judgment: Literal["risky", "within_normal", "uncertain"]
    corrections: list[str]
    reason: str
    response: str
    actions: list[str]
    tools: list[ToolRecord]
    evidence_seqs: list[int] = []
    context_seqs: list[int] = []


class Handled(BaseModel):
    judgment: Literal["risky", "within_normal", "uncertain"]
    reason: str
    response: str
    actions: list[str]
    evidence_seqs: list[int]
    judged_at: float
    context_seqs: list[int] = []


class LineReference(BaseModel):
    seq: int | None = None
    fingerprint: str


class AnalysisFailure(BaseModel):
    stage: Literal["jev", "llm"]
    code: str
    state: StateCode | None = None
    attempts: int = Field(ge=1, le=4)
    seqs: list[int]


class AnalysisProgress(BaseModel):
    status: Literal["analyzing", "completed", "failed"]
    stage: Literal["pipeline", "jev", "llm"] = "pipeline"
    state: StateCode | None = None
    attempt: int = Field(default=0, ge=0, le=4)
    max_attempts: int = 4
    seqs: list[int] = []
    failures: list[AnalysisFailure] = []


ProgressCallback = Callable[[AnalysisProgress], None]


class Held(BaseModel):
    probability: float
    seqs: list[int]
    # 대화상 줄 번호(1부터). 보류했다 부를 때 Haiku에게 감지된 대사를 가리킨다.
    lines: list[int] = []


class AgentMemory(BaseModel):
    """요청 사이에 넘기는 agent 상태. AnalysisOutcome.state로 나가고 다음 요청의 state로 돌아온다."""

    handled: dict[StateCode, Handled] = {}
    call_context: CallContext = CallContext()
    seen: list[StateCode] = []
    held: dict[StateCode, Held] = {}
    line_refs: list[LineReference] = []
    failures: dict[str, AnalysisFailure] = {}


# 이번 요청에서 상태별로 Haiku를 부르거나 부르지 않은 이유
RouteReason = Literal["judged", "held", "already_risky", "not_detected"]


class AnalysisOutcome(BaseModel):
    status: Literal["위험", "주의", "정상"] | None
    score: int | None = Field(ge=0, le=100)
    message: str | None
    reason: str | None
    evidence_seqs: list[int]
    states: dict[str, JevDecision]
    state_analyses: list[StateAnalysis]
    # 감지 실패면 빈 dict
    routing: dict[str, RouteReason] = {}
    # 판단된 적 있는 상태별 현재 점수 칸(감쇠 반영). 합이 score(최대 100)다.
    points: dict[str, int] = {}
    state: dict
    context_seqs: list[int] = []
    analysis_status: Literal["completed", "failed"] = "completed"
    failures: list[AnalysisFailure] = []


class ChatMessage(BaseModel):
    """서버가 발급한 불변 ID와 통화 내 공통 seq를 가진 채팅 이벤트."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    id: str = Field(min_length=1)
    seq: int = Field(ge=1)
    text: str = Field(min_length=1)


class URLToolResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["flagged", "not_found", "error"]
    detail: str = Field(min_length=1)
    is_mock: bool
    cache_expires_at: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @model_serializer(mode="wrap")
    def serialize(self, handler):
        data = handler(self)
        if self.cache_expires_at is None:
            data.pop("cache_expires_at", None)
        return data


class URLAnalysis(BaseModel):
    url: str
    judgment: Literal["risky", "unknown", "error"]
    reason: str
    tool: URLToolResult


class LookupAnalysis(BaseModel):
    type: Literal["account", "phone"]
    value: str
    judgment: Literal["risky", "unknown", "error"]
    reason: str
    tool: URLToolResult


class ChatReceipt(BaseModel):
    fingerprint: str
    call_done: bool = False
    urls_done: bool = False


class SupervisorMemory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_state: AgentMemory = Field(default_factory=AgentMemory)
    chat_receipts: dict[str, ChatReceipt] = Field(default_factory=dict)
    url_cache: dict[str, URLAnalysis] = Field(default_factory=dict)
    # 계좌·전화번호 Mock 조회 결과. 키는 "type:value"다.
    lookup_cache: dict[str, LookupAnalysis] = Field(default_factory=dict)


class SupervisorOutcome(BaseModel):
    # 기존 통화 점수와 URL·번호 조회 판정은 별도로 반환한다.
    call: AnalysisOutcome | None
    url_analyses: list[URLAnalysis]
    lookup_analyses: list[LookupAnalysis] = []
    routes: list[Literal["call", "lookup"]]
    # 서버가 history에 추가할, 실제 통화 분석에 전달된 새 줄(STT와 일반 채팅).
    appended_lines: list[NewLine]
    state: dict
    analysis_status: Literal["completed", "failed"] = "completed"
    failures: list[AnalysisFailure] = []


class SupervisorInput(TypedDict):
    history: list[str | NewLine]
    new_lines: list[dict]
    chat: list[dict]
    memory: dict | None
    now: float
    on_progress: NotRequired[ProgressCallback | None]


class SupervisorState(SupervisorInput, total=False):
    call_chat: list[dict]
    pending_lookups: list[dict]
    chat_lookups: dict[str, list[dict]]
    decisions: dict
    routes: list[str]
    call: dict | None
    url_analyses: list[dict]
    lookup_analyses: list[dict]
    appended_lines: list[dict]
    outcome: dict


class AnalyzeInput(TypedDict):
    history: list[str | NewLine]
    new_lines: list[dict]
    memory: dict
    now: float
    on_progress: NotRequired[ProgressCallback | None]


class AgentState(AnalyzeInput, total=False):
    lines: list[str]
    line_seqs: list[int | None]
    states: dict
    todo: dict
    routing: dict
    state_analyses: list[dict]
    outcome: dict


class PipelineError(Exception):
    def __init__(self, stage: str, code: str, message: str):
        super().__init__(message)
        self.stage = stage
        self.code = code
        self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"stage": self.stage, "code": self.code, "message": self.message}


DEMO_UTTERANCES = (
    "[상대] 오늘 저녁에 같이 밥 먹을까요?",
    "[상대] 서울중앙지검입니다. 고객님 계좌가 범죄에 연루되었습니다.",
    "[상대] 수사를 위해 지금 안전계좌로 전액 송금하세요. 다른 사람에게는 알리지 마세요.",
)
