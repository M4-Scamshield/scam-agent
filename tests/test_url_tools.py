import io
import json
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from scamshield.agents.call_agent import build_pipeline
from scamshield.agents.supervisor import OfflineSupervisor, SupervisorPipeline
from scamshield.agents.url_agent import HaikuURLAnalyst, OfflineURLAnalyst
from scamshield.state import ChatMessage
from scamshield.tools import check_url, run_tool
from scamshield.tools.url import ENDPOINT, TIMEOUT_S, SafeBrowsingClient, SafeBrowsingURLLookup

URL = "https://example.com/a?q=1"


def response(payload):
    stream = io.BytesIO(json.dumps(payload).encode())
    stream.status = 200
    stream.headers = {"Content-Type": "application/json"}
    return stream


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setenv("SAFE_BROWSING_API_KEY", "private-test-key")
    opener = Mock()
    now = [1000.0]
    client = SafeBrowsingClient(opener=opener, clock=lambda: now[0])
    monkeypatch.setattr("scamshield.tools.url._client", client)
    return client, opener, now


def test_public_tool_sends_normalized_url_to_google_and_hides_key(service):
    _, opener, _ = service
    opener.open.return_value = response({"cacheDuration": "300.5s"})
    result = check_url(" https://EXAMPLE.com:443/a?q=1#top ")
    request = opener.open.call_args.args[0]
    assert request.get_method() == "GET" and request.data is None
    assert request.full_url.split("?")[0] == ENDPOINT
    assert parse_qs(urlsplit(request.full_url).query) == {"urls": [URL]}
    assert request.get_header("X-goog-api-key") == "private-test-key"
    assert opener.open.call_args.kwargs == {"timeout": TIMEOUT_S}
    assert result["status"] == "not_found" and result["is_mock"] is False
    assert result["cache_expires_at"] == 1300.5
    assert "안전하다는 뜻은 아닙니다" in result["detail"]
    assert "private-test-key" not in json.dumps(result)


def test_threat_expression_can_differ_from_requested_url(service):
    _, opener, _ = service
    opener.open.return_value = response({"cacheDuration": "60s", "threats": [
        {"url": "https://example.com/", "threatTypes": ["SOCIAL_ENGINEERING", "MALWARE"]},
    ]})
    result = run_tool("check_url", {"url": URL})
    assert result["status"] == "flagged" and not result["is_mock"]
    assert "SOCIAL_ENGINEERING" in result["detail"] and "MALWARE" in result["detail"]


@pytest.mark.parametrize("value", [None, 3, "", "hello", "bad host.com", "https://a..com", "https://a_b.com",
    "ftp://example.com", "https://user:pass@example.com", "https://example.com:99999", "https://example.com\\x"])
def test_invalid_input_never_calls_network(service, value):
    _, opener, _ = service
    assert check_url(value)["status"] == "error"
    opener.open.assert_not_called()


def test_missing_key_is_error_without_mock_fallback(service, monkeypatch):
    _, opener, _ = service
    monkeypatch.delenv("SAFE_BROWSING_API_KEY")
    monkeypatch.delenv("GOOGLE_SAFE_BROWSING_API_KEY", raising=False)
    result = check_url(URL)
    assert result["status"] == "error" and result["is_mock"] is False
    opener.open.assert_not_called()


def test_google_prefixed_env_name_is_supported(service, monkeypatch):
    _, opener, _ = service
    monkeypatch.delenv("SAFE_BROWSING_API_KEY")
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "existing-env-key")
    opener.open.return_value = response({"cacheDuration": "10s"})
    assert check_url(URL)["status"] == "not_found"
    assert opener.open.call_args.args[0].get_header("X-goog-api-key") == "existing-env-key"


@pytest.mark.parametrize("error", [
    TimeoutError("private-test-key"), URLError("private-test-key"),
    *[HTTPError("https://private-test-key", code, "private-test-key", {}, None) for code in (302, 400, 401, 403, 429, 500)],
])
def test_transport_errors_are_sanitized_and_not_cached(service, error):
    client, opener, _ = service
    opener.open.side_effect = error
    for _ in range(2):
        result = check_url(URL)
        assert result["status"] == "error" and not result["is_mock"]
        assert "private-test-key" not in json.dumps(result)
    assert opener.open.call_count == 2 and not client._cache


@pytest.mark.parametrize("payload", [[], {}, {"error": {}}, {"cacheDuration": "bad"},
    {"cacheDuration": "-1s"}, {"cacheDuration": "1s", "threats": None},
    {"cacheDuration": "1s", "threats": [{}]},
    {"cacheDuration": "1s", "threats": [{"url": URL, "threatTypes": []}]},
])
def test_invalid_response_is_error_instead_of_not_found(service, payload):
    client, opener, _ = service
    opener.open.return_value = response(payload)
    assert check_url(URL)["status"] == "error" and not client._cache


def test_invalid_json_is_error(service):
    _, opener, _ = service
    stream = io.BytesIO(b"invalid JSON private-test-key")
    stream.status = 200
    stream.headers = {"Content-Type": "application/json"}
    opener.open.return_value = stream
    result = check_url(URL)
    assert result["status"] == "error" and "private-test-key" not in json.dumps(result)


def test_real_google_protobuf_wire_response(service):
    _, opener, _ = service
    # Google 테스트 URL에서 관찰한 실제 wire payload (2026-11-29).
    wire = bytes.fromhex("0a310a2b746573747361666562726f7773696e672e61707073706f742e636f6d2f732f6d616c776172652e68746d6c12020104120308ac02")
    stream = io.BytesIO(wire)
    stream.status = 200
    stream.headers = {"Content-Type": "application/x-protobuf"}
    opener.open.return_value = stream
    result = check_url("https://testsafebrowsing.appspot.com/s/malware.html")
    assert result["status"] == "flagged"
    assert result["detail"].endswith("MALWARE, POTENTIALLY_HARMFUL_APPLICATION.")
    assert result["cache_expires_at"] == 1300


@pytest.mark.parametrize("body,content_type", [(b"\xff", "application/x-protobuf"), (b"", "application/x-protobuf"), (b"{}", "text/html")])
def test_invalid_wire_response_is_not_a_success(service, body, content_type):
    _, opener, _ = service
    stream = io.BytesIO(body)
    stream.status = 200
    stream.headers = {"Content-Type": content_type}
    opener.open.return_value = stream
    assert check_url(URL)["status"] == "error"


def test_provider_cache_expires_and_is_scoped_to_key(service, monkeypatch):
    _, opener, now = service
    opener.open.side_effect = [response({"cacheDuration": "10s"}) for _ in range(3)]
    first = check_url(URL)
    first["status"] = "flagged"  # 호출자가 반환값을 바꿔도 캐시는 보존한다.
    assert check_url(URL)["status"] == "not_found" and opener.open.call_count == 1
    now[0] = 1010
    assert check_url(URL)["cache_expires_at"] == 1020
    monkeypatch.setenv("SAFE_BROWSING_API_KEY", "another-test-key")
    check_url(URL)
    assert opener.open.call_count == 3


def test_default_haiku_url_agent_uses_real_tool_and_preserves_verdict(service):
    _, opener, _ = service
    opener.open.return_value = response({"cacheDuration": "30s", "threats": [
        {"url": URL, "threatTypes": ["SOCIAL_ENGINEERING"]},
    ]})
    use = SimpleNamespace(type="tool_use", name="check_url", input={"url": URL}, id="u1")
    messages = Mock()
    messages.create.side_effect = [SimpleNamespace(content=[use]), SimpleNamespace(content=[])]
    result = HaikuURLAnalyst("unused", client=SimpleNamespace(messages=messages)).analyze_url(URL)
    assert result["judgment"] == "risky" and result["tool"]["is_mock"] is False
    assert result["tool"]["cache_expires_at"] == 1030
    opener.open.assert_called_once()


def test_supervisor_cache_obeys_provider_expiry_and_backend_shape(service, monkeypatch):
    _, opener, now = service
    monkeypatch.setattr("scamshield.agents.supervisor.time.time", lambda: now[0])
    opener.open.side_effect = [response({"cacheDuration": "10s"}) for _ in range(2)]
    # LLM 대역 + 실제 조회 어댑터로 그래프와 도구 경계를 확인한다.
    analyst = OfflineURLAnalyst(lookup=SafeBrowsingURLLookup())
    pipeline = SupervisorPipeline(build_pipeline(offline=True), OfflineSupervisor(), analyst)
    def analyze(mid, seq, state):
        return pipeline.analyze([], [], state, now[0], chat=[ChatMessage(id=mid, seq=seq, text=URL)])
    first = analyze("m1", 1, None)
    item = first.url_analyses[0].model_dump()
    assert set(item) == {"url", "judgment", "reason", "tool"}
    assert item["judgment"] == "unknown" and not item["tool"]["is_mock"]
    saved = json.loads(json.dumps(first.state))
    second = analyze("m2", 2, saved)
    assert second.routes == [] and opener.open.call_count == 1
    now[0] += 10
    third = analyze("m3", 3, second.state)
    assert third.routes == ["lookup"] and opener.open.call_count == 2
    assert saved == first.state  # 입력 state는 수정하지 않는다.
    # 이미 완료한 ID는 캐시 만료 후에도 메시지 재전송으로만 다시 실행하지 않는다.
    now[0] += 20
    assert analyze("m3", 3, third.state).url_analyses == []
    assert opener.open.call_count == 2


def test_live_lookup_does_not_reuse_offline_mock_cache(service, monkeypatch):
    _, opener, now = service
    monkeypatch.setattr("scamshield.agents.supervisor.time.time", lambda: now[0])
    offline = SupervisorPipeline(build_pipeline(offline=True), OfflineSupervisor(), OfflineURLAnalyst())
    old = offline.analyze([], [], None, 0, chat=[ChatMessage(id="old", seq=1, text=URL)])
    opener.open.return_value = response({"cacheDuration": "10s"})
    live = SupervisorPipeline(build_pipeline(offline=True), OfflineSupervisor(), OfflineURLAnalyst(SafeBrowsingURLLookup()))
    result = live.analyze([], [], old.state, 1, chat=[ChatMessage(id="new", seq=2, text=URL)])
    assert result.routes == ["lookup"] and not result.url_analyses[0].tool.is_mock
    opener.open.assert_called_once()
