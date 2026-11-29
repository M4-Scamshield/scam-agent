# main 변경 후 BE 배포 요청

## 문제와 목표

agent `main` 변경만으로는 BE 배포가 시작되지 않아 운영 bridge가 이전 agent를 사용한다. 사용자 요청에 따라 `main` 머지 시 기존 BE 배포를 호출한다.

## 범위와 완료 조건

이 저장소에 push·수동 배포 요청 Action과 토큰 설정 안내를 추가한다. BE 소스·runner·배포 구조는 변경하지 않는다. 트리거·기존 dispatch 계약·오류 처리를 검증하고 실제 원격 배포 여부를 구분해 인계한다.

## 관련 문서

[배포 계약](../../../docs/design/deployment.md) · [요구](spec.md) · [설계](design.md) · [작업](tasks.md) · [검증](work.md)
