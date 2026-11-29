# 배포 요청 요구사항

- 원본 `scam-agent/main` push(PR 머지 포함)와 `main` 수동 실행으로만 배포 job을 수행한다.
- BE `deploy.yml`의 `workflow_dispatch`를 `dev`, boolean `all=true`로 호출해 재실행 시에도 빌드한다.
- `BE_DEPLOY_TOKEN`을 사용하며 토큰 누락·API 오류는 실패로 처리한다. 토큰을 로그에 출력하지 않는다.
- 요청 job의 성공과 BE의 실제 배포 완료를 구분한다.
- YAML·Actions 문법과 성공·토큰 누락·API 실패 경로를 운영 호출 없이 검증한다. 운영 검증은 `main` 반영과 Secret 등록 후 별도 확인한다.

상세 계약과 설정은 [배포 설계](../../../docs/design/deployment.md), 적용은 [change 설계](design.md), 실행 근거는 [work](work.md)에 있다.
