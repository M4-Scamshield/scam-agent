# 작업 기록

## 2026-12-05

브랜치: scam-agent·BE_ScamShield `feat/decision-trace`(BE는 `dev`에서 분기).

### 검증(TDD 순서)

| 범위 | 먼저 확인한 실패 | 구현 후 결과 |
|---|---|---|
| agent `tests/test_graph.py` 6개 | 6 failed(`routing` 속성 없음) | `uv --cache-dir .venv/uv-cache run --locked pytest -q` 221 passed |
| 브리지 `agent-bridge/tests` 2개 | 2 failed | `AGENT_DIR=$PWD uv ... pytest ../BE_ScamShield/pipeline/backend/agent-bridge/tests -q` 31 passed |
| Java `AgentContractTest` 3개 | `compileTestJava` 컴파일 오류 3개 | `./gradlew --offline -q compileTestJava` 통과. 테스트 실행은 못 함 |
| FE `tests/live-analysis.spec.ts` 1개 | 1 failed(판단 상세 없음) | typecheck·build 통과, Playwright 56 passed. 화면 캡처 확인 뒤 되돌림 |

### 한계와 다음 행동

- 로컬에 Docker가 실행 중이 아니어서 Java DB 테스트는 로컬에서 실행하지 못했고 PR CI에서 확인했다.
- 실제 Jev·Haiku 호출로 trace를 확인하지 않았다. 대역 Jev·Haiku 테스트만 실행했다.
- FE: 판단 상세를 AI 분석 탭에 붙여 화면을 확인했으나, 사용자가 "관리자 페이지 같은 데서 보면 좋겠다, 일반 화면에서는 안 보여줘도 될 듯"이라고 해 FE 변경 5개 파일을 모두 되돌렸다. FE `feat/decision-trace` 브랜치는 변경 없이 남아 있다. 별도 페이지는 조회 API·접근 권한이 필요해 후속으로 둔다.
- 사용자 요청으로 커밋·PR했다: [scam-agent#24](https://github.com/M4-Scamshield/scam-agent/pull/24), [BE_ScamShield#18](https://github.com/M4-Scamshield/BE_ScamShield/pull/18). PR 직전 agent 221 passed, 브리지 31 passed, Java 컴파일 통과를 다시 확인했다. BE PR CI([run 47495596268](https://github.com/M4-Scamshield/BE_ScamShield/actions/runs/47495596268)): 브리지 pytest·분석 파이프라인(Testcontainers MySQL, V8 포함)·시그널링 3개 job 통과. `AgentContractTest`의 trace 저장·전달, trace 없는 예전 응답 테스트가 PASSED로 실행됐다.
