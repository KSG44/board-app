# 구현 검증 기록

2026-11-06 기준. 이전 README의 Compose/HTTP/영속성 기록과 이번 실행 결과를 구분한다. 사용자가 Actions Variable/Secret 등록 완료를 확인했으며, 값은 조회하지 않았다. 이번 후속 작업에서는 GitHub 원격 변경과 VM 접속/설치를 수행하지 않았다.

## 이번에 통과한 검사

- 가상환경 Python 3.12.3 / Django 5.2.17 / Gunicorn 26.2.0 확인.
- `DATABASE_PATH=:memory: .venv/bin/python backend/manage.py test posts`: 기존 Django 테스트 11개 성공.
- Django `check`, `makemigrations --check --dry-run`: 성공.
- `python3 -m unittest discover -s scripts -p 'test_*.py'`: 도우미/배포 갱신 회귀 테스트 14개 성공. SHA 형식 거부, 두 이미지 동시 변경, 잘못된 이미지 소유자 거부, 기존 키 미회전, 키 표준입력 전달, 클러스터 오류 시 중단 검증.
- 실제 workflow가 호출하는 `scripts/promote_images.sh`를 임시 로컬 Git 저장소와 bare 저장소에서 검증하는 테스트를 저장소에 추가. 최초 두 태그 갱신, 재실행 no-op, 원격 역할의 로컬 저장소에 들어온 최신 소스 감지, 문서만 변경 시 진행, 수동 태그 복구 보존, push 거부 시 실패를 검증. 실제 GitHub 원격에는 접속하지 않음.
- `kubectl kustomize k8s/app`: API 접속 없이 렌더링 성공. 앱 자원 6개, Namespace 일치, Service/Pod selector, Backend replica 1/Recreate, 데이터 자원 관리 경계 확인.
- YAML 구문 분석, workflow의 모든 `run`에 대한 `bash -n`, `node --check frontend/app.js`: 성공.
- 직전 로컬 구현 단계의 Compose v5.5.1 `docker compose config --quiet`: 성공. 기존 Compose 파일은 변경하지 않음. Push 직전 재검사 결과는 아래에 별도로 기록한다.
- 공식 Argo CD v3.4.13 설치 파일의 Git blob/SHA256 확인. 동일 원본을 임시 디렉터리에 놓고 고정 설치 Kustomization의 URL만 로컬 파일로 치환해 렌더링 성공. 7개 workload의 자원 patch와 polling 설정 확인. 원격 다운로드가 포함된 VM 설치 명령 자체를 실행한 것은 아님.
- Actions 5개가 참조하는 release 태그와 commit SHA를 GitHub API 연결 도구로 확인.
- `git diff --check`: 성공. 신규 파일의 줄 끝 공백도 별도로 검사.
- Semgrep 로컬 규칙 5개로 Python/JavaScript 검사: 탐지 없음. 외부 코드 전송·규칙 다운로드·전체 보안 감사는 수행하지 않음.
- 영문 보고서 초안 PDF 갱신: A4 4페이지, 배포 미검증 표시. PDF 구조/페이지 수 확인. GUI에서의 시각 검토는 아직 하지 않음.

## 이번 환경의 제한

- GitHub CLI/API 직접 연결 실패. 연결된 GitHub 도구로 공개 저장소와 기존 main SHA를 읽는 것은 성공.
- Docker CLI는 있으나 소켓 접근이 거부되어 컨테이너 빌드/기동은 재검증하지 못함. 이전 작업에서 Compose plugin을 찾지 못했으나 이번에는 v5.5.1을 확인했고 구성 검사를 통과함.
- WSL의 kubectl은 v1.37.0. 실제 v1.29 VM 배포 명령은 VM의 호환 클라이언트를 사용해야 함.
- 이전 작업에서 WSL의 `ssh -p 2221` 확인은 socket 생성 권한 오류로 실패했음. 이번에는 VM 종료 상태라는 사용자 지시에 따라 SSH 시도 자체를 하지 않음.
- 레지스트리 메타데이터에 접근하지 못해 베이스 이미지 digest를 고정하지 않음. 현재 Dockerfile 베이스 태그의 재현성 제한은 보고서에 명시.
- Semgrep의 기본 사용자 설정/로그 경로가 읽기 전용이어서 실패했으나, 해당 경로만 `/tmp/board-app-semgrep`로 바꾼 재검사는 성공. 사용자 HOME이나 시스템 Python은 변경하지 않음.

## 아직 성공으로 기록하지 않은 항목

- Docker 이미지 실제 빌드/push, Docker Hub Public 설정 확인.
- GitHub Actions 실제 run, bot commit 및 GitOps 자동 배포.
- VM 노드 상태, StorageClass/PVC, UID 쓰기 권한, NAT/Ingress 경로.
- Argo CD 실제 설치와 Kubernetes 1.29 호환성, 런타임 메모리.
- 브라우저 CRUD, Pod/VM 재기동 영속성, 백업/복구 리허설.
- 5분 실측 시연 및 VM 증거를 반영한 최종 PDF.

이 항목들은 [배포 절차](deployment.md)와 [시연 체크리스트](demo.md)에 따라 실제 환경에서 완료한다. 초기 이미지 `unconfigured`, 동적 StorageClass 또는 Local PV의 placeholder는 검증된 값으로 바꾸기 전 배포하지 않는다.

## Push 직전 점검

- CI는 main push와 수동 실행을 지원하며, 쓰기 권한은 이미지 태그 갱신 job에만 부여한다. 두 이미지 게시 성공 후 Git 태그를 함께 변경한다. Actions가 사용하는 GITHUB_TOKEN push는 새 push workflow를 시작하지 않으며, 태그 변경 경로도 paths-ignore에 포함된다.
- 앱 렌더링 결과의 이미지 저장소는 `gon22/board-app-backend`, `gon22/board-app-frontend`다. 별도 storage-check Pod도 소유자를 명시했다. 초기 unconfigured 태그는 실제 게시 후 교체해야 한다.
- .env 변형 파일, SQLite 확장자, 개인 키와 kubeconfig, 자격증명 디렉터리의 ignore 규칙을 보완했다. 알려진 토큰/개인 키 패턴과 SQLite 파일 헤더를 커밋 후보에서 검사해 탐지 없음. .gitignore는 이미 추적 중인 파일이나 임의 이름의 소스에 직접 쓴 비밀값까지 막지 못한다.
- CI에는 클러스터 연결 단계가 없고 kubectl은 오프라인 kustomize 렌더링에만 사용된다. VM이 꺼져 있어도 CI와 이미지/태그 게시를 먼저 실행할 수 있다. Docker Hub 저장소의 Public 설정과 main 보호 규칙의 bot 쓰기 허용은 실제 실행 전 확인한다.
- 이번 점검에서도 실제 GitHub Push, 원격 변경과 VM 접속/배포는 수행하지 않았다.
- Push 직전 Django 테스트 11개, 도우미 테스트 14개, 워크플로 구조/쉘 구문, 앱 렌더링, ignore 대표 사례 26개, 커밋 후보 51개에 대한 알려진 비밀값 패턴/SQLite 헤더 검사와 diff 검사를 통과했다. 기존 앱과 Compose 파일 변경 없음.
- 이번 `docker compose config --quiet`는 두 시도 모두 SIGBUS로 종료되어 검사를 완료하지 못했다. 설정 오류로 판정할 근거는 없으며 Docker/Compose 실행 환경 확인 후 다시 검사해야 한다. 이 오류 때문에 실제 Compose 실행 성공을 이번 점검 결과로 주장하지 않는다.
