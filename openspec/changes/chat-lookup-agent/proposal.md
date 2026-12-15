# 채팅 URL·계좌번호·전화번호 조회 에이전트

상태: 진행 중(구현·실제 Jev·Haiku 확인 완료, BE·FE 후속). 이슈 [#21](https://github.com/M4-Scamshield/scam-agent/issues/21).

## 문제와 목표

채팅에서는 URL만 별도 조회한다. 채팅에 나온 계좌번호·전화번호는 통화 분석에서 Jev가 F1·F3을 감지했을 때만 조회될 수 있어, 사용자가 "이 계좌 괜찮아?"처럼 번호만 물으면 조회되지 않는다.

2026-11-30 사용자는 URL 전용 에이전트를 URL·계좌번호·전화번호를 같은 Tool Calling 구조로 조회하는 조회 에이전트로 넓히기로 했다(이슈의 방안 1). 계좌·전화번호는 실제 API 대신 사기 계좌·사기 전화번호 Mock 목록을 사용한다. 데모 범위다.

## 범위와 제외 범위

- 채팅에서 계좌번호·전화번호 추출, 조회 에이전트의 Tool Calling 확장, Mock 목록 보강, Supervisor 라우팅·캐시·채팅 처리 상태 확장, offline 경로, 응답의 새 `lookup_analyses` 필드.
- 제외: 실제 계좌·전화번호 조회 API, BE 브리지·FE 표시(후속), 통화 분석(F1·F3) Tool Calling 구조 변경, STT 줄의 번호 조회.
- 사용자 결정(2026-11-30): 결과는 새 필드 `lookup_analyses`, 점수 미반영, agent 저장소만 변경.
- 사용자 결정(2026-12-15): 채팅 URL·계좌·전화번호의 위험 결과도 점수에 넣는다. 통화 중 조회와 같은 규칙(계좌 F1, 전화·URL F3)을 쓴다.

## 완료 조건

[spec](spec.md)의 동작을 offline·대역 Haiku 테스트로 확인하고 기존 전체 테스트·문서 검사를 통과한다. 기존 `url_analyses`와 BE가 import하는 `extract_urls`는 바뀌지 않는다. 실제 Haiku·Jev 호출 검증 여부는 work에 따로 기록한다.

## 관련 상위 설계와 change 문서

[Supervisor·채팅 계약](../../../docs/design/supervisor-and-chat.md), [Google Safe Browsing change](../google-safe-browsing-url/proposal.md), [Jev Supervisor·URL change](../jev-supervisor-url/proposal.md), [spec](spec.md), [design](design.md), [tasks](tasks.md), [work](work.md)
