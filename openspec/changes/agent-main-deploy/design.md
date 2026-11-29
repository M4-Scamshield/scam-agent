# 배포 요청 적용 방법

기존 agent에는 배포 Action이 없다. 로컬과 원격 BE `dev`의 `.github/workflows/deploy.yml`에서 `workflow_dispatch.inputs.all`, runner guard의 `dev` 제한, agent `main` pull·bridge 빌드를 확인했다.

[deploy-backend.yml](../../../.github/workflows/deploy-backend.yml)에서 checkout 없이 Ubuntu runner의 `gh api`로 기존 workflow를 호출한다. JSON 본문으로 `all`의 boolean 형식을 유지한다. 저장소·브랜치 job 조건과 최소 기본 권한, Secret 사전 검사, 5분 제한을 둔다. 이미 시작한 요청은 concurrency로 취소하지 않는다.

새 BE 이벤트나 서버 접근을 만들지 않고 기존 CI·빌드·상태 확인을 재사용한다. `all=true`의 전체 서비스 재빌드 비용을 수용해 재실행도 확실히 빌드하도록 한다. agent SHA 고정과 BE 실행 완료 대기는 이번 범위에 넣지 않는다.

설정·데이터 흐름은 [공통 배포 계약](../../../docs/design/deployment.md), 검증·원격 설정 상태는 [work](work.md)를 따른다.
