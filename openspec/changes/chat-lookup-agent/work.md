# 진행과 검증 기록

## 2026-11-30 범위 결정과 스펙 작성

이슈 [#21](https://github.com/M4-Scamshield/scam-agent/issues/21)을 기준으로 브랜치 `feat/chat-lookup-agent`를 main(`3ebf4c3`)에서 만들었다. BE `dev`의 `agent-bridge/server.py`가 `url_analyses`를 `item["url"]`로 묶고 `extract_urls`를 import하며 `routes`는 사용하지 않음을 확인했다.

사용자 결정: 결과는 새 필드 `lookup_analyses`, 통화 점수 미반영, agent 저장소만 변경. 진행 순서는 스펙 → Codex 스펙 리뷰 → 구현 → Codex 코드 리뷰이며, 데모용이므로 리뷰는 가볍게 한다.

## 2026-11-30 Codex 스펙 리뷰

Codex CLI(`gpt-6-luna`, read-only)로 리뷰했다. 기본 설정 모델 `gpt-6.1-sol`은 ChatGPT 계정에서 지원되지 않아 모델을 지정했다. 지적 3건을 반영했다: 번호만 있는 채팅의 call 강제 여부와 offline 규칙, Jev 입력 `pending_lookups` 형식과 lookup 필수 조건, `routes` 값 `url`→`lookup`이 의도한 계약 변경임을 명시.

## 2026-11-30 구현

- [url_agent.py](../../../scamshield/agents/url_agent.py): `extract_numbers`, `has_non_lookup_text`(기존 `has_non_url_text` 대체), `analyze_number`. Haiku 두 번 호출 구조를 `_lookup_with_tool`로 묶어 URL·번호가 함께 쓴다. 시스템 프롬프트를 조회 전반으로 넓혔다. `extract_urls`·`analyze_url` 계약은 그대로다.
- [mock.py](../../../scamshield/tools/mock.py): 사기 계좌 1개 추가, `FRAUD_PHONES` 추가(기관 대표번호 비교보다 먼저 flagged).
- [state.py](../../../scamshield/state.py): `LookupAnalysis`, `lookup_cache`, `lookup_analyses`, routes `lookup`.
- [supervisor.py](../../../scamshield/agents/supervisor.py): `pending_lookups`·`chat_lookups`, 노드 `lookup_agent`, 번호 판정 검증·캐시·receipt. [jev_agent.py](../../../scamshield/agents/jev_agent.py)의 질문 키 `lookup`, CLI 번호 결과 출력.
- 테스트: 추출 규칙, 번호 Tool Calling 강제·거부, 번호 전용 채팅 라우팅·캐시 재사용·재전송, 오류 재시도, 사기 전화번호 Mock. 기존 테스트는 경로 이름 변경만 반영했다.

## 2026-11-30 Codex 코드 리뷰

지적 1건(낮음): 하이픈 없는 대표번호 `15881234`를 추출하지 않는다. `15000000원` 같은 금액 오탐을 막으려는 의도이므로 코드는 유지하고 [spec](spec.md) 추출 표에 하이픈 표기만 인정한다고 명시했다.

## 2026-11-30 전화번호 안내 문구

실제 확인에서 채팅 전화번호의 not_found 안내가 F3용 문구("대표번호 목록과 비교할 수 없거나 일치합니다")로 나와 어색했다. 사용자 요청으로 기관이 없으면 "사기 신고 이력이 조회되지 않았습니다", 대표번호와 일치하면 "사기 신고 이력이 없고 {기관} 대표번호와 일치합니다"로 나눴다. 판정(status)은 바꾸지 않았다.

## 2026-11-30 커밋·PR

사용자 요청으로 `6e08623`을 커밋해 push하고 [PR #22](https://github.com/M4-Scamshield/scam-agent/pull/22)(Closes #21)를 만들었다. PR 전에 인접 BE 브리지 테스트를 `AGENT_DIR`로 이 브랜치에 연결해 15개 통과를 확인했다(main 기준도 15개 통과).

## 2026-12-15 실제 사례 Mock 데이터

브랜치 `feat/real-case-mock-data`. 사용자가 공개 자료에서 모은 사례를 [mock.py](../../../scamshield/tools/mock.py)에 추가했다. 계좌는 금융감독원 채권소멸 공고의 페퍼저축은행 사기이용계좌 4개다. 전화번호는 기관 번호 앞에 지역번호를 붙인 사칭 번호 4개(`02-112`, `02-1588-2100`, `031-1588-2100`, `02-1588-9999`)와 `010-4444-0000`이다. 명의인 이름은 넣지 않았다. 판정 규칙은 바꾸지 않았다.

`02-112`는 5자리라 채팅 추출 대상이 아니다. `check_phone`을 직접 호출하면 flagged다. [test_mock_tools.py](../../../tests/test_mock_tools.py)에 조회·추출 테스트를 추가했다. 테스트를 먼저 작성했을 때 조회 9건이 실패했고, 데이터 추가 후 전체 228개가 통과했다. offline CLI에서 `02-1588-2100`과 `328-61-21-1967524`가 risky로 나왔다.

## 검증

| 명령 또는 확인 | 결과 | 근거·한계 |
|---|---|---|
| `uv run --locked pytest -q` | 215 passed | `~/.cache`가 root 소유라 `UV_CACHE_DIR`를 임시 경로로 지정해 실행 |
| `uv run --locked python -m scamshield --offline --chat "이 계좌 괜찮아? 111-222-3333-4444 그리고 010-0000-1111"` | 경로 `call, lookup`, 계좌·전화 risky, 통화 상태 정상 | 조회 결과가 점수에 반영되지 않음을 확인 |
| `uv run --locked python -m scamshield --offline --auto` | 기존과 같이 통화 상태 위험·점수 60 | 통화 경로 회귀 없음 |
| `uv run --locked python -m scamshield.export_graph --supervisor` | 그래프 그림 갱신(`lookup_agent`) | |
| `check_docs.py` | PASS | 링크·인덱스 범위 |
| 실제 Jev Supervisor + offline 통화·조회 대역(채팅 6건) | 번호·URL만 있거나 확인만 묻는 채팅 4건은 `lookup`만, 송금 요구가 있는 채팅은 `call, lookup`(통화 위험), 일반 채팅은 `call`. PipelineError 없음 | `.env`의 TypeSafe 키 사용. 일회성 스크립트이며 테스트로 추가하지 않음 |
| 실제 Jev·Haiku 전체 경로(채팅 4건 + 캐시 재사용 1건) | Haiku가 매번 요청 값 그대로 `check_account`·`check_phone`을 한 번씩 호출. 사기 계좌·전화는 risky, `02-123-4567`·`1588-1234`는 unknown. 송금 요구 채팅만 `call, lookup`(통화 위험 50), 나머지는 `lookup`만. 같은 계좌를 다른 메시지로 보내면 Haiku 호출 없이 캐시 사용 | `.env`의 Anthropic·TypeSafe 키 사용. Safe Browsing 키가 없어 live URL 조회는 이번에 확인하지 않음. 일회성 스크립트 |

## 남은 사항과 다음 행동

BE 브리지와 FE가 `lookup_analyses`를 읽어 표시하도록 별도 저장소에서 후속 작업한다. PR #22 리뷰·병합 후 change 상태를 완료로 바꾼다.

[tasks](tasks.md), [spec](spec.md)
