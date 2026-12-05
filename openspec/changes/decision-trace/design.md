# 설계

## 데이터 흐름

agent `AnalysisOutcome.routing·points` → 브리지 `trace(outcome)` → 응답 `trace` → Java `AnalysisResponse.trace`(JsonNode) → `analysis_result.trace` 컬럼(V8 migration)·outbox `analysis_result` payload. FE 일반 화면은 읽지 않는다.

## 파일별 변경

| 저장소 | 파일 | 변경 |
|---|---|---|
| scam-agent | `scamshield/state.py` | `RouteReason`, `AnalysisOutcome.routing·points`, `AgentState.routing` |
| scam-agent | `scamshield/agents/call_agent.py` | `detect_states`가 routing을 만들고 `finalize`가 routing·points를 내보낸다 |
| BE | `agent-bridge/server.py` | `trace(outcome)`, `to_response`에 `trace`, URL 전용 응답은 `[]` |
| BE | `agent-bridge/contract/*.json` | 응답 예시에 `trace` 추가 |
| BE | `AnalysisResponse.java`, `ResultApplier.java`, `V8__decision_trace.sql` | `trace` 저장·전달 |

## 결정과 대안

- trace 스키마는 브리지에만 둔다. Java는 JsonNode로 저장·전달만 해 agent 쪽 변경이 Java 수정을 요구하지 않는다.
- BE CI·배포는 agent `main`을 쓰므로 브리지는 `routing`·`points`가 없는 결과에서 `route`·`points`를 null로 둔다.
- FE 일반 화면에 표시하지 않는다(2026-12-05 사용자 결정). 판단 상세는 관리·분석용이라, 필요하면 조회 API와 별도 페이지(접근 권한 포함)를 후속 이슈로 만든다. 그 전까지는 DB에서 확인한다.
