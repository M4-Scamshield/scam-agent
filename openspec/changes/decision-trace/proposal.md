# 분석 요청별 판단 기록(decision trace)

상태: 진행 중(agent·BE 구현과 로컬 테스트 완료, Java DB 테스트·PR 남음). 이슈 [#23](https://github.com/M4-Scamshield/scam-agent/issues/23).

## 문제와 목표

점수가 오르지 않거나 예상과 다를 때, 분석 요청마다 Jev가 상태(F1~F6)를 어떻게 감지했고 Claude(Haiku)를 왜 부르거나 부르지 않았는지, Haiku 판단이 어떻게 보정되어 몇 점이 되었는지 알 수 없다. 2026-12-05 사용자는 이 기록을 분석 결과마다 남기기로 했다. FE 일반 통화 화면에 "판단 상세"를 붙였다가, 같은 날 사용자 결정으로 일반 화면에서는 보여 주지 않기로 했다(관리·분석용 정보라서). 작업은 TDD(테스트 먼저 작성·실패 확인 후 구현)로 한다.

## 범위와 제외 범위

- agent: `AnalysisOutcome`에 상태별 라우팅 이유 `routing`과 현재 점수 칸 `points`를 추가한다.
- BE 브리지: agent 결과로 상태별 `trace` 6행을 만들어 응답에 넣는다. 예전 agent(`routing`·`points` 없음)에서도 동작한다.
- BE Java: `analysis_result.trace`(JSON, nullable)에 저장하고 `analysis_result` SSE payload로 그대로 전달한다. 해석하지 않는다.
- 제외: FE 표시(일반 화면에 보이지 않음. 별도 관리·분석 페이지는 후속 이슈), trace 조회 API, 원문 발화·계좌·전화번호 기록(seq만 남긴다), 점수 정책 변경. 당분간 확인은 DB `analysis_result.trace` 조회로 한다.

## 완료 조건

[spec](spec.md)의 동작을 agent·브리지·Java 계약 테스트로 확인하고 문서 검사를 통과한다. 실행하지 못한 검증은 [work](work.md)에 구분해 남긴다.

## 관련 상위 설계와 change 문서

[상태와 그래프](../../../docs/design/state-and-graph.md), [spec](spec.md), [design](design.md), [tasks](tasks.md), [work](work.md)
