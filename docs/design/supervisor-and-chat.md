# Jev Supervisor·채팅·조회 계약

상태: 2026-11-23 사용자 요청대로 구현, PR 대상 전체 API 없는 테스트 124개 통과. 실제 모델·BE 연결은 후속이다. 검증과 한계는 [work](../../openspec/changes/jev-supervisor-url/work.md)에 기록한다. 2026-11-30 채팅 조회 대상을 URL·계좌번호·전화번호로 넓혔다([change](../../openspec/changes/chat-lookup-agent/work.md)). 기존 통화 분석은 [State·Graph](state-and-graph.md)를 유지한다.

## 입력과 실행

입구는 [SupervisorPipeline](../../scamshield/agents/supervisor.py)의 `analyze(history, new_lines, state, now, *, chat=None)`다. `build_supervisor_pipeline(offline=True)`는 명시적인 규칙 대역이다. live는 Jev Supervisor와 기존 Jev 감지·Haiku 분석, Haiku 조회 agent를 사용한다. live URL 검색은 Google Safe Browsing v5, offline은 명시적 Mock이다. 2026-11-29 전환은 [변경 기록](../../openspec/changes/google-safe-browsing-url/work.md)에 있다.

```mermaid
flowchart TD
    I[새 STT·chat·이전 state] --> P[update_context: 검증·중복 제외·URL·번호 추출]
    P --> S[Jev Supervisor: call/lookup]
    S -->|통화 분석| C[call_agent: 기존 F1~F6·Haiku 분석]
    S -->|조회 전용| U[lookup_agent: Haiku Tool Calling → URL·계좌·전화 도구]
    S -->|새 작업 없음| F[finalize]
    C -->|새 조회 값 있음| U
    C -->|없음| F
    U --> F
```

| 입력 | 계약 |
|---|---|
| `history` | 이전 통화 분석에 전달한 전체 줄. `{seq, text}` 또는 state의 번호 대응이 있는 문자열 목록. 서버 보관. Supervisor 라우팅에는 보내지 않는다. |
| `new_lines` | 이번 새 STT `{seq, text}`. 채팅 전용 호출이면 빈 목록 가능. STT 재전송 제거는 서버 책임. |
| `chat` | `{id: str, seq: int, text: str}` 목록. 새 메시지만 보내는 것을 권장하지만 이전 채팅을 포함해도 완료한 ID는 제외한다. |
| `state` | 이전 Supervisor 응답의 state. 새 통화면 `None`. 기존 통화 state를 이전하려면 `{"call_state": old_state}`로 감싼다. |
| `now` | 유한한 초 단위 시각. 통화 점수 시간 계산에 사용한다. |

`seq`는 STT·채팅을 통틀어 서버가 발급하는 순서/근거 번호다. 이번에 통화 분석에 전달할 줄끼리 중복되면 오류다. ID는 통화 안에서 불변이며 텍스트·seq가 바뀌면 새 ID를 쓴다. 같은 ID가 다른 내용으로 오면 오류다.

Supervisor는 처리하지 않은 STT·채팅과 `pending_lookups`(`[{type, value}]`, type은 `url`·`account`·`phone`)만 보고 call/lookup을 독립적으로 고른다. STT나 조회 값 없는 새 채팅은 call이 필수이고, 조회할 새 값이 있으면 lookup이 필수다. 모델이 이를 누락하면 오류로 올려 입력을 조용히 소비하지 않는다. 조회 값과 송금 요구 등이 함께 있는 채팅은 두 경로로 갈 수 있다. 조회 값만 있는 채팅은 통화 경로 없이 조회할 수 있다. offline 대역은 URL·번호를 뺀 텍스트가 남으면 call도 고른다. 둘 다 필요하면 통화→조회 순서로 실행하므로 조회 경로 선택이 STT를 밀어내지 않는다. 2026-11-30 경로 이름을 `url`에서 `lookup`으로 바꿨다(BE 브리지는 `routes`를 쓰지 않는다).

## 응답과 상태

구조를 내보낼 때 `python -m scamshield.export_graph --supervisor`는 실제 컴파일된 상위·하위 그래프를 시각화용으로 연결해 `call_agent` 내부의 Jev 감지·`analysis_agent` 호출·조건부 skip까지 보여준다. 하위 START/END만 제외하고 상위 call 진입과 lookup/done 복귀 간선은 보존한다. 실행 방식은 바꾸지 않는다. `--compact`를 추가하면 내부를 접은 보기를 별도 파일로 출력한다.

`SupervisorOutcome`은 `call`(이번 통화 분석 또는 `None`), `url_analyses`, 계좌·전화번호 결과 `lookup_analyses`(`{type, value, judgment, reason, tool}`), 실제 실행한 `routes`, 서버가 history에 추가할 `appended_lines`, 다음 요청의 `state`다. 일반 채팅은 `[사용자 입력] …` 줄로 통화 분석에 전달하며 STT와 seq 순서로 정렬한다. 원래 채팅은 서버가 별도로 보관한다. 2026-12-15부터 채팅 조회 결과가 위험이면 통화 상태를 올린다: 계좌는 F1, 전화번호·URL은 F3을 위험으로 두며 통화 중 도구가 `flagged`일 때와 같다. 이미 위험이면 근거 seq만 더하고, 조회만 한 요청이어도 다시 계산한 통화 결과를 `call`로 반환한다. `unknown`·`error`는 점수에 넣지 않는다([change spec](../../openspec/changes/chat-lookup-agent/spec.md)).

2026-11-28 `analysis_status`·`failures`와 선택적 `on_progress` 콜백을 추가했다. 통화 감지·분석의 재시도와 근거 선택은 [통화 계약](state-and-graph.md)을 따른다. 진행 이벤트는 analyzing을 전달하고 상위 작업 종료 시 completed/failed를 한 번 보낸다. 통화 내부 완료를 URL 작업 종료 전에 노출하지 않는다. 통화 분석이 없거나 이미 완료한 채팅만 재전송해도 이전 소진 실패는 보존해 반환한다. 이 상태는 통화 분석 완료 여부이며 URL 판정은 기존 url_analyses로 별도 확인한다. Supervisor 라우팅 자체와 URL agent의 재시도 정책은 이번에 변경하지 않았다. 실제 화면·네트워크 전송은 미연결이다.

`SupervisorMemory`는 다음 네 가지를 가진다.

| 필드 | 의미 |
|---|---|
| `call_state` | 기존 AgentMemory(판단·보류·시각·통화 맥락). 대화 원문은 포함하지 않는다. |
| `chat_receipts` | ID별 `{fingerprint, call_done, urls_done}`. 원문 대신 내용/seq의 해시와 경로별 완료 여부. `urls_done`은 이름은 유지하고 메시지의 URL·번호 조회 완료를 뜻한다. |
| `url_cache` | 정규화 주소별 성공한 조회 결과. `risky` 또는 `unknown`. 실제 결과는 Google 유효기간 안에서만 재사용하고 오류는 캐시하지 않는다. |
| `lookup_cache` | `type:value`(예: `account:11122233334444`)별 성공한 번호 Mock 조회 결과. 만료 없이 통화 범위에서 재사용하고 오류는 캐시하지 않는다. |

두 완료 플래그가 true인 메시지는 다시 라우팅하지 않는다. URL 실패 시 `urls_done=false`를 유지한다. 이미 통화 분석한 채팅은 실패 URL을 재시도해도 다시 통화 분석하지 않는다. 여러 주소 중 성공한 것은 재사용하고 실패한 주소만 조회한다. 다른 ID의 채팅이 같은 URL을 보내도 통화 내 캐시를 쓴다. 이 캐시는 통화 범위이며 전역·영구 안전 인증이 아니다.

## URL 도구와 판정

공백으로 구분된 HTTP(S), `www.`, 일반 도메인 주소를 추출한다. scheme/host 대소문자·기본 port·fragment·빈 path를 정규화하고 path/query는 보존한다. 이메일·사용자 인증 정보가 있는 주소는 조회 대상에 넣지 않는다. 난독화된 `hxxp`, 띄어 쓴 주소, URL 뒤에 붙은 조사 같은 자연어의 모든 경계를 지원하는 추출기는 아니다.

[URL agent](../../scamshield/agents/url_agent.py)는 요청 URL만 `check_url`로 호출할 수 있다. 다른 주소·도구 호출은 실행하지 않는다. 한 URL에 모델 최대 2회(도구 요청과 결과를 받은 마무리), 조회는 1회다. 도구 미호출은 오류다. 마무리 모델 실패에도 받은 tool 결과는 보존하며, 모델이 안전하다고 말해도 도구 근거를 바꾸지 못한다.

| 도구 결과 | URL 판정 |
|---|---|
| `flagged` | `risky` |
| `not_found` | `unknown` — 안전하다는 뜻이 아님 |
| `error` | `error` — 재시도 대상 |

live는 [tools/url.py](../../scamshield/tools/url.py)의 check_url(url)로 Google Safe Browsing v5 GET /v5/urls:search를 호출한다. 입력은 HTTP(S) URL 문자열 하나이며 scheme 생략은 HTTPS로 보완한다. 공유 [정규화](../../scamshield/urls.py)에서 호스트·port·인증 정보·공백 등을 검증한다. 대상 사이트에는 접속하지 않는다.

키는 SAFE_BROWSING_API_KEY, 대체 이름은 GOOGLE_SAFE_BROWSING_API_KEY이며 앞 이름이 우선이다. .env 자동 로드는 하지 않는다. 키는 고정 Google endpoint의 X-Goog-Api-Key 헤더에만 넣고 redirect를 거부한다. timeout은 10초, 자동 재시도는 없다. 키 누락·권한·429·통신·파싱 실패는 URL별 error, is_mock=false로 반환하며 원시 오류·키는 출력하지 않는다. Jev·Haiku 자체 인증·설정 오류의 PipelineError 계약은 유지한다.

v5 실제 응답은 Protobuf이며 tools의 최소 proto·생성 파일·protobuf 런타임으로 파싱한다. JSON Content-Type도 지원한다. 잘못된 body·위협 목록·캐시 유효기간을 정상 미조회로 처리하지 않는다. 위험 유형은 detail에 표시한다. Google [공식 API](https://developers.google.com/safe-browsing/reference/rest/v5/urls/search)를 따른다.

실제 성공 결과에는 tool.cache_expires_at(UNIX 초)을 추가한다. Google cacheDuration으로 계산해 키·URL별 프로세스 캐시(최대 1,024개)와 Supervisor state 캐시에 적용한다. 새 메시지에는 만료 결과·유효기간 없는 과거 live 결과·Mock 결과를 재사용하지 않는다. 완료한 ID는 만료 후 재전송만으로 다시 분석하지 않는다. 오류는 캐시하지 않으며 프로세스 캐시는 대화 원문을 보관하지 않는다.

offline은 고정 목록 MockURLLookup으로 is_mock=true를 반환하고 만료 필드를 추가하지 않는다. live 실패에 offline을 대신하지 않는다. 미조회는 두 모드 모두 사이트 안전의 보장이 아니다.

기존 backend bridge는 {url, judgment, reason, tool}에 messageId·senderId·seq를 붙여 url_analyses로 전달한다. tool은 JSON 객체이므로 만료 시각은 선택 필드다. 새 HTTP endpoint나 메시지 메타데이터 발급을 추가하지 않는다.

## 계좌·전화번호 조회

URL을 뺀 채팅에서 숫자·하이픈 값을 찾아 숫자만 남긴다. 휴대폰·`02`·지역·인터넷 번호와 하이픈 표기의 `1[5-9]XX-XXXX` 대표번호를 전화번호로, 나머지 10~14자리를 계좌번호로 본다. 금액·짧은 번호는 조회하지 않는다. 띄어 쓴 번호나 10~14자리 주문번호 같은 오탐·누락은 데모 범위에서 허용한다.

조회 agent는 값 하나마다 Haiku에 해당 도구(`check_account`·`check_phone`)를 강제한다. 요청 값과 다른 값·다른 도구·허용하지 않은 인자는 실행하지 않고, 모델 최대 2회·조회 1회, 판정은 위 표처럼 도구 결과로 정한다. 조회는 [Mock 목록](../../scamshield/tools/mock.py)의 지어낸 사기 계좌·사기 전화번호이며 live에서도 `is_mock=true`다. `check_phone`은 사기 번호를 기관 대표번호 비교보다 먼저 `flagged`로 반환하며, 통화 분석 F1·F3도 같은 목록을 쓴다. BE·FE는 `lookup_analyses`를 채팅 옆에 따로 표시한다.

## 서버와 agent의 책임

agent는 요청 동안만 상태를 사용한다. checkpointer·프로세스 전역 대화 저장소가 없으므로 인스턴스를 바꿔도 이전 state를 전달해야 한다. 새 state 없이 이전 메시지를 보내면 새 입력으로 간주한다.

서버는 통화별 history·채팅 원문·최신 state·메시지 ID/seq를 저장한다. 응답의 appended_lines를 history에 추가하는 일과 state 갱신을 함께 저장하고, 같은 방의 요청을 직렬화하거나 버전 충돌을 검사해야 한다. 같은 오래된 state로 동시에 호출하거나 저장 전 응답을 잃으면 모델·도구가 다시 호출될 수 있다. 완료 플래그만으로 분산 환경의 정확히 한 번 실행을 보장하지 않는다. 서버의 요청 ID 중복 제거·재시도 정책·통화 종료 시 보존/정리는 별도 구현이다.

## 관련 문서

[기능상 위험 검토](../analysis/runtime-risk-review.md)는 수정 전 코드의 관찰이다. [분석 실패 대응 change](../../openspec/changes/analysis-failure-handling/proposal.md)에서 통화 진행·실패 전달을 추가했으며, 혼합 URL 라우팅 누락은 후속으로 남겼다.

[통화 계약](state-and-graph.md), [입력 흐름](mvp-flow.md), [아키텍처](../architecture/overview.md), [proposal](../../openspec/changes/jev-supervisor-url/proposal.md), [spec](../../openspec/changes/jev-supervisor-url/spec.md), [design](../../openspec/changes/jev-supervisor-url/design.md), [tasks](../../openspec/changes/jev-supervisor-url/tasks.md), [work](../../openspec/changes/jev-supervisor-url/work.md)
