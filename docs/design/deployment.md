# agent 변경과 BE 배포 연결

상태: 2026-11-29 사용자 요청으로 워크플로를 추가하고 `BE_DEPLOY_TOKEN` Secret 등록을 확인했다. 원격 활성화에는 `main` 반영이 필요하다. 토큰의 실제 호출 권한과 운영 배포는 아직 검증하지 않았다.

## 트리거와 책임

[deploy-backend.yml](../../.github/workflows/deploy-backend.yml)은 `scam-agent/main` push(PR 머지 포함)와 `main`에서의 수동 실행으로 BE 배포를 요청한다. 파일 경로 필터는 두지 않는다. 다른 브랜치·fork 저장소에서는 배포 job을 실행하지 않는다.

호출 대상은 [BE deploy.yml](https://github.com/M4-Scamshield/BE_ScamShield/blob/dev/.github/workflows/deploy.yml)의 `workflow_dispatch`이며, 입력은 `ref=dev`, `all=true`다. BE 운영 runner guard가 `dev`의 push·수동 실행만 허용하므로 `repository_dispatch`나 agent `main` ref를 전달하지 않는다.

BE는 자체 CI를 통과한 뒤 서버의 `scam-agent/main`을 fast-forward하고 컨테이너를 빌드·기동·상태 확인한다. `all=true`는 이전 실패 후 소스 HEAD만 갱신된 경우에도 재빌드를 보장하며 API·signal·bridge 전체를 강제 빌드한다. 서버가 가져오는 버전은 배포 시점의 최신 `main`이다. 호출을 시작한 agent SHA로 고정하지 않는다.

agent의 dispatch는 취소하지 않고, 실제 배포의 직렬화는 기존 BE `deploy-prod` concurrency가 담당한다. GitHub concurrency는 모든 push를 FIFO로 보존하는 큐가 아니므로 대기 중인 요청은 최신 요청으로 대체될 수 있다. 최신 `main`을 배포하는 계약으로 사용한다.

## 최초 설정

`scam-agent`의 **Settings → Secrets and variables → Actions → New repository secret**에 다음을 등록한다.

| 이름 | 값과 권한 |
|---|---|
| `BE_DEPLOY_TOKEN` | Resource owner `M4-Scamshield`, 대상 저장소 `BE_ScamShield`, Repository permissions **Actions: Read and write**인 fine-grained PAT. 조직 승인이 필요하면 승인 후 사용한다. |

토큰은 채팅이나 파일에 넣지 않고 GitHub Secret에 직접 등록한다. 기본 `GITHUB_TOKEN` 대신 이 토큰을 사용하며 workflow의 기본 권한은 비워 둔다. 토큰이 없으면 API 호출 전에 설정 안내와 함께 실패하고, 권한·만료·API 오류도 실패로 반환한다. 권한 기준은 [GitHub workflow dispatch API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event), 인증 대안은 [GitHub 토큰 안내](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token)를 따른다.

## 운영 확인과 재실행

`main` 반영·Secret 등록 후 agent의 **Deploy backend**를 `main`에서 실행하거나 다음 `main` push로 확인한다. agent Action의 성공은 요청 수락이며 운영 배포 완료가 아니다. [BE Deploy 실행 결과](https://github.com/M4-Scamshield/BE_ScamShield/actions/workflows/deploy.yml)에서 CI·빌드·상태 확인을 확인한다. 실패 시 원인을 수정하고 agent Action을 다시 실행하면 강제 재빌드 요청을 보낸다.

## 관련 문서

- [현재 아키텍처](../architecture/overview.md)
- [변경 요구](../../openspec/changes/agent-main-deploy/spec.md) · [적용 방법](../../openspec/changes/agent-main-deploy/design.md)
- [검증과 남은 작업](../../openspec/changes/agent-main-deploy/work.md)
