# 진행과 검증 기록

## 2026-11-29 범위와 구현

Google 기반 check_url과 tools/ 정리 요청을 구현한다. 기존 experiments/plan.md 수정과 데이터·실험·로컬 e2e·미등록 문서는 보존한다. 기존 Mock change를 덮어쓰지 않고 이번 실제 도구 전환을 별도로 기록한다.

[tools 패키지](../../../scamshield/tools/__init__.py), [URL 도구](../../../scamshield/tools/url.py), 공유 정규화·URLToolResult 만료 필드·URL agent 기본 어댑터·Supervisor 캐시·환경변수 예시·[도구 테스트](../../../tests/test_url_tools.py)를 변경했다. [적용 설계](design.md)와 [공통 계약](../../../docs/design/supervisor-and-chat.md)을 따른다.

## 검증 진행

초기 관련 테스트 103개 통과 후 실제 Google v5가 application/x-protobuf를 반환함을 확인했다. alt=json은 실제 400 Unsupported Output Format이었다. Protobuf 지원·실제 wire fixture 검사를 추가했다. 생성에는 grpcio-tools 1.85.4를 사용했다.

.env의 키 이름은 GOOGLE_SAFE_BROWSING_API_KEY여서 두 이름을 지원했다. 키 값을 출력·수정하지 않았다. 실제 조회는 example.com → not_found, testsafebrowsing.appspot.com/s/malware.html → flagged(MALWARE, POTENTIALLY_HARMFUL_APPLICATION), 모두 is_mock=false·cacheDuration 300초였다. 대상 사이트에는 접속하지 않고 Google API에만 요청했다. 실제 Jev·Haiku는 호출하지 않았다.

uv run이 .python-version의 3.12로 기존 3.14 환경을 교체하려다 접근 거부로 일부 의존성을 제거했다. .venv/Scripts/uv.exe sync --locked --python .venv/Scripts/python.exe로 복구했다. 이후 기존 Python 3.14.3으로 검증한다. protobuf를 직접 의존성으로 추가하고 uv.lock을 갱신했다.

## 최종 검증

| 명령·확인 | 실제 결과 | 한계 |
|---|---|---|
| python -X utf8 -m pytest -q (실험 정리 전 작업 트리) | 206 passed, 7 failed, 97.10초 | 당시 실패는 기존 미추적 tests/test_plan1_dataset.py. 원본 실험 코드에 load_rows와 --unit/--name 기능이 없어 실패했음. 아래 후속 삭제 전 결과 |
| python -X utf8 -m pytest -q (관리 파일+이번 변경 임시 사본) | 205 passed, 56.09초 | git ls-files의 현재 파일과 신규 tools/·urls.py·test_url_tools.py·이번 change만 복제. 기존 미추적 실험 파일 제외 |
| python -X utf8 -m pytest -q tests/test_url_tools.py tests/test_url_agent.py tests/test_haiku.py tests/test_supervisor.py | 108 passed, 4.55초 | 마지막 스키마 설명·코드 정리 후 관련 회귀 재확인 |
| python -X utf8 -m pytest -q ../BE_ScamShield/pipeline/backend/agent-bridge/tests | 29 passed, 7.07초 | 기존 offline bridge 테스트, backend 코드 변경 없음 |
| 실제 Google v5 API | 일반 주소 not_found, Google 테스트 악성 주소 flagged | is_mock=false, 유효기간 300초. 실제 사이트 안전 인증이나 실제 Jev·Haiku 품질 검사 아님 |
| 기존 SupervisorBridge + 실제 Google 조회 | HTTP 200, risky, is_mock=false | messageId=m1·senderId=p2·seq=1 보존, call_analyzed=false·score=null. 라우터·통화 LLM만 offline 대역을 사용하고 URL은 실제 조회 |
| check_docs.py --root <임시 사본> | PASS: 65문서·845로컬 링크 | 인덱스·필수 파일·링크. 본문은 실제 구현과 별도 검토 |
| check_docs.py (실험 정리 전 작업 트리) | 기존 인덱스 누락 11건 | 미추적 synthetic-call-dataset 1개와 local-full-stack-e2e·reading-room-call-dataset의 문서 각 5개. 아래 후속 삭제 전 결과 |
| uv.exe lock --check --offline --python .venv/Scripts/python.exe | 통과 | 잠금 의존성 검사 |
| git diff --check | 통과 | CRLF 변환 알림만 존재 |

기준 문서의 Mock 전용 표현, tools.py 로컬 링크, 환경변수·캐시·오류 설명을 현재 구현에 맞췄다. README·아키텍처/설계 인덱스·Supervisor 계약·통화 계약·입력 흐름·프로젝트 컨텍스트·과거 change 후속 링크를 갱신했다. 기존 위험 분석의 도구 링크는 새 registry로 연결했다. 원래 실험·데이터·로컬 e2e 파일은 수정하지 않았다.

## 남은 사항과 다음 행동

배포 환경에서는 agent 프로세스에 지원 키 이름 중 하나를 주입하고 protobuf를 포함한 갱신 uv.lock 의존성을 설치한다. 기존 bridge JSON 계약은 유지하므로 backend DTO 변경은 필요하지 않다. 실제 Jev Supervisor·Haiku URL 모델·화면·분산 저장의 통합 검증은 후속이다. 현재 작업 트리의 기존 실험 테스트와 미등록 문서는 각 원래 change에서 이어간다.

[tasks](tasks.md), [spec](spec.md).

## 사용자 후속 요청: 실험 데이터 정리와 게시

2026-11-29 사용자가 커밋·푸시와 기존 실험 데이터 삭제를 요청했다. 이번 작업 시작 전 남아 있던 미추적 리딩방 데이터·검증기·검증 보고서·readingScamp 결과 4개·화자별 테스트·연결된 설계/change 문서를 삭제했다. experiments/plan.md에서는 해당 실험 후속 절만 제거했고, 기존 배경 설명 수정은 그대로 남겨 이번 커밋에서 제외한다. 삭제 대상은 저장소 내부 절대 경로와 미추적 여부를 확인했다. 저장소가 관리하는 기존 다른 실험 자료는 삭제하지 않았다.

앞선 7개 테스트 실패와 문서 누락 중 6건은 제거한 리딩방 실험 파일에서 발생했던 과거 결과다. 별도 local-full-stack-e2e 문서 5개와 scripts/local_e2e 파일은 실험 데이터가 아닌 기존 연동 작업이므로 이번 커밋에 포함하지 않는다. 작업 트리 전체 문서 검사는 이 별도 change의 인덱스 미등록 5건이 남고, 게시 대상 사본의 문서 검사는 통과한다.

게시 브랜치는 feat/google-safe-browsing-url, 대상 원격은 origin이다. URL 도구 코드·회귀 테스트·기준 문서·이번 change·잠금 의존성만 커밋한다. .env의 키 값과 기존 연동·실험 변경은 제외한다.

정리 후 현재 작업 트리에서 `python -X utf8 -m pytest -q` 전체 205개가 66.00초에 통과했다. `git checkout-index`로 만든 실제 커밋 대상 사본도 문서 65개·링크 845개 검사를 통과했다. `git diff --cached --check`를 통과했고, main과 origin/main은 같은 커밋에서 이번 브랜치를 시작했다.

## PR 게시와 인계

구현 커밋 `3279ee5`를 origin/feat/google-safe-browsing-url에 푸시했고, 사용자 요청으로 main 대상 [PR #19](https://github.com/M4-Scamshield/scam-agent/pull/19)를 생성했다. 저장소 PR 템플릿에 변경 결과·리뷰 순서·요구별 근거·실제/대역 검증·환경변수와 배포 후속을 작성했다. 이 게시 기록은 별도 문서 커밋으로 같은 PR에 반영한다. 다음 검토는 tools/url.py → URL agent·Supervisor → 테스트·공통 계약 순서로 진행한다. merge는 후속이다.
