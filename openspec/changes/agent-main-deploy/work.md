# 진행과 검증 기록

## 실제 완료 범위

2026-11-29 [배포 Action](../../../.github/workflows/deploy-backend.yml)과 [배포 계약·설정 안내](../../../docs/design/deployment.md)를 추가했다. 기존 BE 배포를 `dev`, `all=true`로 호출하며 BE 저장소는 수정하지 않았다.

시작 시 `main`의 HEAD는 `e36008d`였다. 기존 변경 `experiments/plan.md`, 미추적 `openspec/changes/local-full-stack-e2e/`, `scripts/`는 보존한다. `gh secret list`·repository secrets API에서 agent 저장소 Secret이 비어 있음을 확인했다. 토큰을 생성·등록하지 않았다.

## 검증

| 명령 또는 확인 | 결과 | 근거·한계 |
|---|---|---|
| `gh api`로 원격 BE `dev` 배포 workflow 조회 | 확인 | `workflow_dispatch`, boolean `all`, `dev` branch·runner guard, agent `main` pull을 확인. 로컬 BE 파일과 호출 계약이 일치한다. |
| `actionlint -shellcheck= .github/workflows/deploy-backend.yml` | 통과 | 공식 release v1.7.12 Windows 바이너리를 임시 경로에 받아 SHA256을 release checksums와 비교한 후 실행. ShellCheck는 미설치로 제외했다. |
| `.venv/Scripts/python.exe -`로 YAML 파싱·`bash -n`·mock `gh` 실행 | 통과 | main 트리거·원본 저장소/브랜치 조건, 성공(exit 0), 토큰 누락(exit 1·호출 없음), API 실패(exit 22·성공 요약 없음), endpoint·JSON boolean·토큰 미출력 확인. 실제 GitHub 호출은 shell 함수로 대체했다. |
| 문서 검사(현재 작업 폴더) | 기존 오류 5건 유지 | 시작 전·추가 후 모두 미추적 `local-full-stack-e2e` 다섯 문서의 OpenSpec 인덱스 미등록만 보고했다. 해당 기존 작업은 변경하지 않았다. |
| 관리 파일의 현재 내용 + 이번 신규 파일을 임시 사본에 복사해 `check_docs.py` 실행 | 통과 | 71 docs/OpenSpec 문서·877개 로컬 링크 검사. 기존 별도 미추적 작업을 제외한 이번 변경 범위 검증이다. |
| `git diff --check` | 통과 | 기존 변경을 포함한 tracked diff의 공백 검사. |

mock 실행의 첫 시도에서는 Windows Git Bash가 `/dev/stdout` 요약 경로를 지원하지 않아 실패했다. 임시 일반 파일로 테스트 경로를 바꾼 후 세 경로 모두 통과했다. workflow 구현 수정은 필요하지 않았다. Python 서비스 소스는 변경하지 않아 서비스 pytest·모델 실호출은 실행하지 않았다.

## 남은 사항과 다음 행동

로컬 구현·검증을 완료했다. 후속 사용자 메시지로 키 등록을 전달받고 `gh secret list --repo M4-Scamshield/scam-agent`에서 `BE_DEPLOY_TOKEN`(갱신 시각 `2026-11-29T08:28:24Z`) 등록을 확인했다. 값은 조회하지 않았고 실제 호출 권한은 미검증이다. 원격 workflows 목록에는 아직 workflow가 없다.

이번 변경 11개 파일만 `chore/agent-main-deploy` 브랜치의 `a9a0670`에 커밋해 push하고 [초안 PR #20](https://github.com/M4-Scamshield/scam-agent/pull/20)을 생성했다(base `main`). Secret 확인 후 PR 대상 문서 검사도 71문서·877링크로 통과했다. 기존 별도 변경은 커밋에 포함하지 않았다. merge는 실행하지 않았다.

PR 검토·`main` 반영 후 agent Action의 dispatch 수락과 BE Deploy의 CI·빌드·상태 확인까지 확인한다. 운영 배포를 요청하지 않았으므로 실제 배포 성공으로 취급하지 않는다. [tasks](tasks.md)에서 진행 상태를 이어간다.
