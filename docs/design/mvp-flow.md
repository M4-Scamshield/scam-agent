# 입력과 실행 흐름

현재 기준은 [State·Graph 계약](state-and-graph.md)이다. 2AS와 기존 Fake Jev·Mock 조회 데모의 기록은 [2AS work](../../openspec/changes/jev-gemini-two-agent/work.md)와 [과거 실행 기록](../../openspec/changes/first-demo/work.md)으로 보존한다.

2026-11-23 상위 [Supervisor·채팅 흐름](supervisor-and-chat.md)을 추가했다. 새 API는 Jev가 call/url 경로를 정하고, call일 때 아래의 기존 흐름을 실행한다. URL 경로는 별도 Haiku의 Tool Calling이며 live는 Google Safe Browsing, offline은 Mock이다. 두 경로를 함께 실행할 수 있고, 완료한 채팅 ID는 제외한다. 기존 통화 전용 API와 CLI 기본 경로도 유지한다.

## 요청 하나의 흐름

1. BE `agent-bridge`(또는 CLI)가 이전 대화 `history`, 이번 새 줄 `new_lines`, 이전 출력 `state`, 시각 `now`로 `CallPipeline.analyze`를 부른다.
2. Jev가 최근 4줄과 새 줄로 F1~F6이 새 줄에 나타났는지 감지한다.
3. 켜진 상태 중 부를 상태만 Haiku가 전체 대화로 판단한다. F3·F5만 켜진 동안은 보류한다.
4. 상태 판단으로 통화 상태·점수·안내를 만들고 다음 요청에 넘길 `state`를 돌려준다.

2026-11-28 실패한 통화 감지·상태 분석에 최초 시도 외 최대 3회 재시도를 추가했다. Haiku에는 시도마다 같은 전체 대화를 전달하고 직접 근거와 보조 맥락 발화를 선택한다. 원래 seq를 검증하며 새 줄 전체를 근거로 복사하지 않는다. `on_progress`는 분석 중과 최종 완료/실패를 전달한다. 소진 실패는 정상 0점으로 반환하지 않으며 CLI도 분석 중·재시도·분석 실패를 표시한다. 실제 프론트 연결은 후속이다. 상세 조건은 [계약](state-and-graph.md)을 따른다.

## 실행 확인

CLI는 대화와 `state`를 직접 들고 요청을 이어 보내며, 시각은 `time.time()`이다. 화자 표시가 없는 입력은 `[상대]` 말로 본다. `--offline --auto`의 준비된 세 문장은 일상 대화 → 기관 사칭·범죄 연루 → 안전계좌 송금 요구다. offline 대역은 키워드 규칙과 고정 판단(F1·F2 `risky`, 나머지 `uncertain`)으로 정상 → 주의 → 위험을 보여 준다. 실제 Jev·Haiku 출력은 모델이 정하므로 대역과 같다고 가정하지 않는다.

직접 텍스트 한 건은 `--text`로 넣는다. 기본 CLI의 Enter 입력과 `--auto`는 세 요청 뒤 끝나는 데모다. 명령·키 설정은 [README](../../README.md), 현재 검증은 [jev-state-agents work](../../openspec/changes/jev-state-agents/work.md)를 따른다.
