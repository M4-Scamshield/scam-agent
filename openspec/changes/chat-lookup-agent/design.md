# 적용 설계

## 기존 구조와 변경할 부분

[Supervisor](../../../scamshield/agents/supervisor.py)는 `update_context`에서 채팅 URL을 `pending_urls`로 모으고, Jev가 `call`·`url` 경로를 정한 뒤 [URL agent](../../../scamshield/agents/url_agent.py)가 URL마다 Haiku로 `check_url`을 강제 호출한다. 이 흐름을 그대로 두고 조회 대상만 URL·계좌·전화번호로 넓힌다.

| 위치 | 변경 |
|---|---|
| `url_agent.py` | `extract_numbers(text)` 추가. `HaikuURLAnalyst`·`OfflineURLAnalyst`에 `analyze_number(type, value)` 추가. 기존 `analyze_url`·`extract_urls`는 유지 |
| `tools/mock.py` | 사기 계좌 목록 보강, `FRAUD_PHONES` 추가 |
| `state.py` | `LookupAnalysis`, `SupervisorMemory.lookup_cache`, `SupervisorOutcome.lookup_analyses` 추가. 도구 결과는 기존 `URLToolResult`를 재사용 |
| `supervisor.py` | 조회 대기 목록에 번호 추가, 경로 `url`→`lookup`, 노드 `url_agent`→`lookup_agent` |
| `jev_agent.py` | Supervisor 질문 `url`→`lookup`, 입력 `pending_lookups` |

모듈 이름 `url_agent.py`는 BE 브리지가 `scamshield.agents.url_agent.extract_urls`를 import하므로 유지한다.

## 책임·인터페이스·데이터 흐름

1. `update_context`: 완료하지 않은 채팅마다 `extract_urls`와 `extract_numbers`(URL을 제거한 본문 대상)를 실행해 `chat_lookups[id]`를 만든다. 캐시에 없는 값만 `pending_lookups`(`{type, value}`, type은 `url`·`account`·`phone`)로 모은다.
2. `supervise`: Jev 입력은 `{"transcript", "chat", "pending_lookups": [{type, value}]}`이고 질문 키는 `call`·`lookup`이다. `lookup`은 `pending_lookups`가 비어 있지 않을 때와 정확히 일치해야 한다. 기존 `plain_chat` 검사는 "URL이 없는 채팅"에서 "조회 값이 없는 채팅"으로 바꾼다. offline Supervisor는 `has_non_url_text`와 같은 방식으로 URL·번호를 뺀 텍스트가 남으면 call을 선택한다.
3. `lookup_agent`: URL은 기존 `analyze_url`, 번호는 `analyze_number`로 조회한다. 결과 판정이 도구 상태와 맞지 않으면 `error`로 바꾼다. 성공은 URL은 `url_cache`, 번호는 `lookup_cache["type:value"]`에 넣는다.
4. `finalize`: 메시지의 모든 조회 값이 캐시에 있으면 `urls_done=true`. 이번 새 채팅의 번호 결과를 `lookup_analyses`로 반환한다. 위험 결과는 `call_state.handled`의 F1(계좌)·F3(전화·URL)에 넣고 [call_agent](../../../scamshield/agents/call_agent.py)의 `summarize`로 통화 결과를 다시 계산해 `call`로 반환한다(2026-12-15).

`analyze_number`는 `analyze_url`과 같은 두 번 호출 구조다. 첫 호출은 해당 도구를 `required_tool`로 강제하고, 입력 키와 숫자 정규화 값이 요청과 같을 때만 Mock을 실행한다. `check_phone`의 선택 인자 `claimed_institution`은 허용하되 조회에는 쓰지 않는다. 번호 캐시는 Mock이므로 URL 캐시의 만료·live 필터를 적용하지 않는다.

## 선택·대안·trade-off

- 응답을 `url_analyses`에 섞지 않는다. BE가 `item["url"]`로 결과를 묶기 때문이다. 화면 표시는 BE·FE가 `lookup_analyses`를 읽는 후속 작업이 필요하다.
- 번호마다 Haiku를 최대 2번 호출한다. LLM 없이 조회할 수도 있지만 URL과 같은 Tool Calling 구조를 유지하는 것이 프로젝트 목표에 맞는다는 사용자 결정을 따른다.
- `urls_done` 필드 이름은 state 호환을 위해 유지하고 의미만 넓힌다. 이전 state에서 완료된 메시지의 번호는 다시 조회하지 않는다.
- 추출 규칙은 데모 수준이다. 띄어 쓴 번호, 10~14자리 주문번호 같은 오탐·누락은 허용한다.

- 점수 반영(2026-12-15): 새 점수 칸을 만들지 않고 통화 중 조회와 같은 F1·F3을 쓴다. 기존 점수 계산·경고·판단 기록을 그대로 쓰는 대신, 위험 계좌 하나만으로 F1(자산 넘기기) 위험이 된다. `call_agent.finalize`의 점수 계산을 `summarize`로 꺼내 Supervisor와 함께 쓴다. 조회만으로 바뀐 결과의 `states`·`state_analyses`는 비어 있다.

## 미정 사항과 검증 방법

BE·FE 표시와 실제 계좌·전화 API는 후속이다. 검증은 `tests/test_url_agent.py`·`tests/test_supervisor.py`·`tests/test_url_tools.py`에 대역 Haiku와 offline 테스트를 추가하고 전체 `pytest`, 문서 검사를 실행한다.

## 관련 상위 설계와 기준 문서

[Supervisor·채팅 계약](../../../docs/design/supervisor-and-chat.md), [proposal](proposal.md), [spec](spec.md), [tasks](tasks.md)
