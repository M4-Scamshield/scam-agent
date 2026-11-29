# Google Safe Browsing 조회와 도구 패키지 정리

2026-11-29 사용자 요청으로 URL Mock을 API key 기반 Google Safe Browsing으로 전환하고 도구 관련 코드를 scamshield/tools/로 모은다.

check_url(url), F3 도구 호출과 Supervisor URL 응답 구조를 유지한다. 실제 조회·입력 검증·실패·캐시 만료·offline Mock·백엔드 브리지 호환을 검증하면 완료다. 백엔드·프론트 변경과 실제 Jev·Haiku 평가는 제외한다.

기존 [Supervisor change](../jev-supervisor-url/proposal.md)의 Mock 범위를 확장한다. [공통 계약](../../../docs/design/supervisor-and-chat.md), [통화 계약](../../../docs/design/state-and-graph.md), [spec](spec.md), [design](design.md), [tasks](tasks.md), [work](work.md).
