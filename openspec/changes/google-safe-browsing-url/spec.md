# 요구사항

- live check_url(url)은 HTTP(S) 주소 하나를 검증·정규화하고 Google v5에 조회한다. 채팅 문장 전체를 받지 않는다.
- SAFE_BROWSING_API_KEY를 우선하고 기존 GOOGLE_SAFE_BROWSING_API_KEY도 지원한다. 키 누락·인증·통신·429·응답 오류는 error이며 Mock으로 대체하지 않는다. 키·원시 오류를 출력하지 않는다.
- Google threats가 있으면 flagged, 없으면 not_found다. 기존 risky·unknown·error 판정과 is_mock을 유지하며 미조회를 안전으로 표현하지 않는다.
- Google cacheDuration을 tool.cache_expires_at(UNIX 초)으로 전달하고 도구·Supervisor 캐시에 적용한다. 만료 결과는 새 메시지에 재사용하지 않는다. 오류는 캐시하지 않고 완료 ID는 재전송만으로 다시 처리하지 않는다.
- offline은 명시적 Mock을 사용해 키가 있어도 네트워크를 호출하지 않는다. live는 이전 Mock 캐시를 새 메시지에 재사용하지 않는다.
- 도구 구현·Mock·스키마·레지스트리는 tools 패키지에 둔다. 기존 import와 backend URLAnalysis 필드 구조를 유지한다.

[공통 계약](../../../docs/design/supervisor-and-chat.md), [통화 계약](../../../docs/design/state-and-graph.md), [proposal](proposal.md), [design](design.md).
