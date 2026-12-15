# 요구사항

## 충족해야 할 동작과 계약

**추출.** 채팅 메시지에서 URL을 먼저 제외한 뒤 숫자열(숫자와 하이픈)을 찾고 숫자만 남겨 정규화한다.

| 종류 | 규칙(숫자만 센 길이) |
|---|---|
| 전화번호 `phone` | 휴대폰 `01[016789]`+7~8자리, 서울 `02`+7~8자리, 지역·인터넷 `0[3-7]X`+7~8자리, 대표번호 `1[5-9]XX-XXXX`(금액과 구별하려고 하이픈 표기만) |
| 계좌번호 `account` | 전화번호가 아니고 10~14자리 |

나머지 숫자(금액·짧은 번호 등)는 추출하지 않는다. 한 메시지에서 같은 값은 한 번만 남긴다.

**조회 에이전트.** URL 조회는 기존 계약 그대로다. 계좌·전화번호는 값 하나마다 Haiku를 호출해 해당 도구(`check_account`·`check_phone`) 하나를 반드시 부르게 한다. 요청 값과 다른 값·다른 도구의 호출은 실행하지 않는다. 모델 호출은 값 하나에 최대 2회, 조회는 1회다. 판정은 도구 결과로 정한다: `flagged`→`risky`, `not_found`→`unknown`, `error`→`error`.

**Mock 도구.** `check_account`의 사기 계좌 목록을 보강하고 `check_phone`에 사기 전화번호 목록을 추가한다. 사기 번호는 기관 대표번호 비교보다 먼저 `flagged`다. 모든 값은 지어낸 예시이며 결과는 live에서도 `is_mock=true`다. 같은 도구를 쓰는 통화 분석 F1·F3에도 보강된 목록이 적용된다.

**Supervisor.** 아직 조회하지 않은 URL·계좌·전화번호를 함께 조회 대기 목록 `pending_lookups`(`[{type, value}]`, type은 `url`·`account`·`phone`)로 모은다. 조회 경로 이름은 `url`에서 `lookup`으로 바꾸며, 응답 `routes` 값도 `lookup`이 된다. 이는 의도한 계약 변경이고 BE 브리지는 `routes`를 사용하지 않는다. `pending_lookups`가 비어 있지 않으면 `lookup`이 필수, 비어 있으면 금지다.

경로 규칙은 URL의 기존 규칙을 번호로 넓힌다. 조회 값이 하나도 없는 새 채팅과 새 STT는 `call`이 필수다. 조회 값이 있는 채팅의 `call` 여부는 Jev가 정한다(조회만 요청한 채팅은 call 불필요). offline은 URL·번호를 뺀 텍스트가 남으면 `call`도 실행한다. 번호 결과는 통화 범위 캐시에 `종류:값` 키로 저장하고 오류는 캐시하지 않는다. 채팅 처리 상태의 `urls_done`은 메시지의 모든 조회(URL·번호) 완료를 뜻한다.

**응답.** `SupervisorOutcome`에 `lookup_analyses: [{type, value, judgment, reason, tool}]`를 추가한다. `type`은 `account`·`phone`, `tool`은 URL과 같은 `{status, detail, is_mock}`이다. `url_analyses`의 형식과 내용은 바꾸지 않는다.

**점수 반영.** 위험(`risky`) 조회 결과는 통화 중 같은 도구가 `flagged`일 때처럼 통화 상태를 위험으로 올린다: 계좌는 F1, 전화번호·URL은 F3(각 40점, 기존 점수 계산·경고 규칙 그대로). 이미 위험인 상태는 근거 seq만 더한다. 새 채팅의 결과와 이번 요청에 새로 조회한 값만 넣고, 재시도 채팅에서 이미 넣은 값은 다시 넣지 않는다. 통화 분석 없이 조회만 했어도 이렇게 상태가 바뀌면 `call`에 다시 계산한 통화 결과를 담는다. `unknown`·`error`는 점수에 넣지 않는다(2026-12-15 사용자 결정).

## 정상·실패 조건

- 목록에 있는 값은 `risky`, 없는 값은 `unknown`이며 안전하다고 표현하지 않는다.
- 모델이 도구를 부르지 않거나 다른 값·도구로 부르면 해당 값은 `error`다. 모델 마무리 실패에도 받은 도구 결과는 보존한다.
- `error`인 값은 캐시하지 않고 해당 메시지의 `urls_done=false`를 유지해 다음 요청에서 다시 조회한다.
- Jev·Haiku 인증·설정 오류의 `PipelineError` 계약은 유지한다.

## 검증 가능한 완료 조건

- 사기 계좌·사기 전화번호가 담긴 채팅 → 각각 `check_account`·`check_phone`이 호출되고 `lookup_analyses`에 `risky`.
- 목록에 없는 번호 → `unknown`. 금액·짧은 숫자 → 추출되지 않음. URL 안의 숫자 → 번호로 추출되지 않음.
- 도구 미호출·다른 값 호출 → `error`, 캐시되지 않음.
- 한 채팅에 URL·계좌·전화가 함께 있으면 각각 결과. 다른 ID의 채팅이 같은 값을 보내면 캐시 재사용. 완료한 채팅 재전송은 다시 조회하지 않음.
- URL만 있는 채팅의 `url_analyses`와 기존 테스트 결과 유지. offline도 같은 범위로 동작.
- 위험 계좌만 있는 채팅 → Jev 통화 감지 없이 `call` 위험·40점·근거 seq. 위험 전화·URL → F3. `unknown` → `call` 없음. 기존 위험 상태에는 근거 seq만 추가.

## 관련 상위 설계와 기준 문서

[Supervisor·채팅 계약](../../../docs/design/supervisor-and-chat.md), [통화 계약](../../../docs/design/state-and-graph.md), [proposal](proposal.md), [design](design.md)
