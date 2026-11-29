# 적용 설계

[tools 패키지](../../../scamshield/tools/__init__.py)로 기존 tools.py를 대체한다. url.py는 Google HTTP·캐시·URLLookup 어댑터, mock.py는 고정 목록, schemas.py는 모델 스키마·상태별 허용 목록, registry.py는 실행이다. URL agent는 추출·모델 호출·판정 조립을 맡고 공통 정규화는 scamshield/urls.py에 둔다.

Google [urls.search](https://developers.google.com/safe-browsing/reference/rest/v5/urls/search)는 GET·urls query를 사용한다. 키는 X-Goog-Api-Key 헤더로 고정 endpoint에만 보내고 redirect를 거부한다. timeout은 10초다. 실제 응답은 Protobuf이므로 최소 safe_browsing.proto·생성된 safe_browsing_pb2.py·protobuf 런타임으로 해석한다. JSON Content-Type 응답도 검증한다. 공개 googleapis v5 proto에는 URL 응답 정의가 없어 최소 wire schema를 별도로 유지하고 실제 Google wire fixture로 검증한다.

도구의 캐시는 키·URL별 최대 1,024개다. Supervisor state의 실제 결과도 만료 시각으로 걸러 인스턴스가 바뀌어도 지킨다. 만료 시각 없는 과거 live 결과와 Mock은 live 새 메시지에 재사용하지 않는다.

인접 BE 저장소 pipeline/backend/agent-bridge/server.py와 AnalysisResponse.UrlAnalysis를 확인했다. 브리지는 기존 {url, judgment, reason, tool}에 messageId·senderId·seq를 붙이고 Java tool은 JsonNode이므로 선택적인 만료 필드를 수용한다. 새 HTTP endpoint는 추가하지 않는다. 백엔드는 agent 프로세스에 키를 주입하고 최신 state를 왕복한다.

생성 파일 재생성: `uvx --from grpcio-tools==1.85.4 python -m grpc_tools.protoc -I . --python_out=. scamshield/tools/safe_browsing.proto`. 생성 코드의 런타임 요구에 맞춰 protobuf>=7.35.1,<8을 잠근다.

[공통 계약](../../../docs/design/supervisor-and-chat.md), [통화 계약](../../../docs/design/state-and-graph.md), [proposal](proposal.md), [spec](spec.md), [work](work.md).
