# 아키텍처 문서

현재 시스템의 구성·책임 경계·데이터 흐름과 실제 구현 범위를 확인한다. 전체 진입점은 [문서 지도](../index.md)다.

| 문서 | 포함한 내용 |
|---|---|
| [현재 Supervisor·상태별 판단 구성](overview.md) | Jev 상위 라우팅·Google URL 조회·offline Mock 도구, 기존 통화 분석, 역할별 코드·서버 상태 저장·컴파일된 그래프 |

계약은 [State·Graph](../design/state-and-graph.md), 사용자 방향은 [컨텍스트](../project-context.md), 현재 진행·검증은 [jev-state-agents work](../../openspec/changes/jev-state-agents/work.md)에 있다. 이전 2AS 기록은 [2AS work](../../openspec/changes/jev-gemini-two-agent/work.md)에 있다. 이전 데모의 실제 실행 기록은 [first-demo](../../openspec/changes/first-demo/work.md)에 보존한다.
