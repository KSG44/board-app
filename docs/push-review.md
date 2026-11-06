# Push 전 변경 범위와 다음 실행

## 현재 상태

- 대상 저장소: `KSG44/board-app`, 브랜치 `main`.
- 사용자 확인: Variable `DOCKERHUB_USERNAME=gon22`, Secret `DOCKERHUB_TOKEN` 등록 완료. 값 조회/복사 없음.
- 이미지: `gon22/board-app-backend`, `gon22/board-app-frontend`, 공개 저장소로 사용.
- GitHub push, 저장소 설정 변경, workflow_dispatch, Docker Hub push를 이번 로컬 작업에서 수행하지 않음.
- VM이 종료되어 있으므로 접속, kubectl API 호출, 배포, Argo CD 설치를 수행하지 않음.

## Push할 파일 그룹

| 파일/디렉터리 | 목적 |
| --- | --- |
| `.github/workflows/ci.yaml` | main CI, 이미지 2개 게시, 배포 태그 커밋 |
| `scripts/update_images.py`, `scripts/promote_images.sh` | 두 이미지 태그 갱신과 오래된 빌드/수동 복구 보호 |
| `scripts/create_secret.py`, `scripts/test_*.py` | VM Secret 생성과 도우미/로컬 Git 회귀 테스트 |
| `k8s/app/` | Deployment 2개, ClusterIP 2개, ConfigMap, Ingress |
| `k8s/bootstrap/` | Namespace, 동적 PVC 또는 정적 Local PV, SQLite 쓰기 점검 |
| `argocd/` | 고정 설치 후보, AppProject, 자동 동기화 Application |
| `README.md`, `.gitignore`, `docs/` | 배포·복구·시연·검증·보고서 초안, 비밀/백업 파일 제외 |

기존 `backend/`, `frontend/`, `compose.yaml`, `scripts/smoke_test.py`는 변경하지 않았다. 앱 API/데이터 모델/CSRF와 Compose 실행 흐름을 유지한다. 이미지 베이스 digest는 접근 가능한 환경에서 확인 후 고정할 후속 항목이다.

## 승인 후 main push가 일으키는 원격 작업

1. GitHub main에 위 변경 업로드.
2. Actions에서 Django 테스트 11개와 도우미 회귀 테스트, 앱 매니페스트 렌더링.
3. 테스트 성공 시 Frontend/Backend 이미지를 각각 `sha-<원본 소스 전체 SHA>`로 Docker Hub에 게시. 기존 태그가 있으면 재사용.
4. 두 게시가 성공하면 `GITHUB_TOKEN`의 `contents: write` 권한으로 두 이미지 태그를 main에 bot 커밋.
5. 토큰 push와 경로 필터로 재귀 CI 실행 방지. 저장소 보호 규칙이 bot push를 막으면 job 실패로 표시.

GitHub Actions는 VM에 SSH하거나 Kubernetes/Argo API를 호출하지 않는다. **VM이 꺼져 있어도 CI와 태그 커밋은 실행될 수 있다.** 실제 CD는 나중에 설치한 Argo CD가 Git을 읽을 때 시작된다.

위 1~4는 모두 원격 변경이며, 이번 작업에서는 실행하지 않았다. 승인 전에 현재 diff를 다시 검토한다:

```bash
git status --short
git diff -- README.md .gitignore
git ls-files --others --exclude-standard
```

새 파일은 아직 untracked이므로 `git diff`만으로 전체 내용이 보이지 않는다. 개별 파일도 열어 확인해야 한다. 승인 후 staging을 했다면 `git diff --cached --stat`와 실제 diff를 확인하고 commit/push한다. 토큰, 실제 Secret YAML, kubeconfig, DB, 백업은 추가하지 않는다.

## VM을 켠 다음 진행할 일

모든 구체 명령은 [배포 문서](deployment.md)에 WSL/Windows/VM별로 구분했다.

1. Windows의 기존 SSH 포워딩으로 Control Plane 접속. VM의 호환 kubectl로 3노드 Ready와 기존 인프라 확인.
2. StorageClass/PV/PVC 조사. 검증한 동적 프로비저너가 없으면 Worker의 Local PV 경로/UID 10001 소유권/nodeAffinity를 준비. 두 스토리지 대안 중 하나만 적용.
3. Namespace와 고정 Django Secret 생성, 게시된 실제 SHA 이미지로 storage-check Pod 실행. SQLite 쓰기 성공과 PVC Bound 확인.
4. 실제 IngressClass와 `board-app.test` host를 확인하고 앱 수동 배포. Frontend 경유 CRUD, Windows 브라우저 CSRF, Pod 재생성 영속성 검증.
5. Argo CD 후보의 설치 시점 지원 상태를 재확인. 서버 dry-run, 구성요소 Ready, Git 연결, Synced/Healthy와 CRUD로 Kubernetes 1.29 호환성 검증. 실패 시 중단.
6. Application을 연결한 후 승인된 새 main push로 자동 배포 E2E와 rollback, VM 재기동 영속성을 확인.
7. 소스 SHA·이미지·bot 커밋·Pod 증거와 실제 시간을 보고서/PDF에 반영.

초기 이미지 `unconfigured`와 스토리지 placeholder는 실제 검증값이 아니므로 이 상태로 VM에 적용하지 않는다. 다른 프로젝트나 기존 클러스터 인프라를 초기화/재설치하지 않는다.
