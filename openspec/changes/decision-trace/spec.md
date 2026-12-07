# 요구사항

## agent 결과

- `routing`은 감지 성공 시 F1~F6 모두에 대해 `judged`(이번에 Haiku 호출), `held`(핵심 상태 감지 전 F3·F5 보류), `already_risky`(이전 판단이 risky라 다시 부르지 않음), `not_detected`(Jev No) 중 하나다. 보류했다 이번에 함께 부르는 상태는 Jev가 No여도 `judged`다. 감지 실패면 빈 dict다.
- Haiku 호출이 실패한 상태도 `judged`이며 `state_analyses`에는 없다.
- `points`는 판단된 적 있는 상태별 현재 점수 칸(감쇠 반영, 정수)이다. 합이 `score`(최대 100)다.

## 브리지 `trace`

- 통화 분석 결과에는 PRIORITY 순서(F1·F3·F2·F5·F4·F6)의 6행이 있다. URL 전용 결과는 빈 목록이다.
- 각 행: `code`, `name`, `jev`(`{verdict, probability}` 또는 null), `route`(또는 null), 이번 판단 `judgment`·`modelJudgment`·`corrections`·`reason`·`tools`(`name`·`status`만)·`evidenceSeqs`·`context_seqs`, 이번 요청 뒤 판단 `current`, `points`, 해당 상태의 `failure`(`stage`·`code`·`attempts`) 또는 null.
- 원문 발화·조회 입력값·키는 들어가지 않는다.

## BE Java

- `trace`는 `analysis_result.trace`에 그대로 저장되고 `analysis_result` 이벤트 payload에 그대로 실린다. 없으면 null이다.

## FE

- 일반 통화 화면은 `trace`를 표시하지 않는다. 기존 FE는 모르는 payload 필드를 무시하므로 변경하지 않는다.
