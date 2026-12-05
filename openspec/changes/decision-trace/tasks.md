# 작업 목록

상태: agent·브리지 구현과 로컬 테스트 완료. Java DB 테스트 실행과 커밋·PR은 남음.

- [x] 이슈 #23을 등록한다.
- [x] agent routing·points 테스트를 먼저 작성해 실패를 확인하고 구현한다.
- [x] 브리지 trace 테스트·계약 예시를 먼저 작성해 실패를 확인하고 구현한다.
- [x] Java 계약 테스트를 먼저 작성해 컴파일 실패를 확인하고 저장·전달을 구현한다(컴파일만 확인).
- [x] FE 판단 상세 UI를 TDD로 구현해 확인했으나, 사용자 결정으로 일반 화면에서 빼고 FE 변경을 되돌렸다.
- [x] 상태와 그래프 설계·BE README 계약을 맞춘다.
- [ ] Java Testcontainers 테스트(`AgentContractTest`)를 BE PR CI에서 확인한다.
- [x] scam-agent·BE를 커밋·PR한다: [scam-agent#24](https://github.com/M4-Scamshield/scam-agent/pull/24)(base `main`), [BE_ScamShield#18](https://github.com/M4-Scamshield/BE_ScamShield/pull/18)(base `dev`). 머지 전.
- [ ] (후속) trace 조회 API와 관리·분석 페이지가 필요하면 별도 이슈로 만든다.

[spec](spec.md), [design](design.md), [work](work.md)
