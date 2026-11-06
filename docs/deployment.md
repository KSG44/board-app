# Kubernetes 배포 및 CI/CD 운영

이 문서는 WSL 소스 작업, Windows 접속, VirtualBox VM 운영을 구분한다. 소스 설정 구현과 실제 클러스터 검증은 별개다. 현재 저장소에는 실제 VM 검증 결과가 없다.

## 1. 환경 확인과 중단 조건

WSL에서 `git status --short`, `git remote -v`로 자신의 변경을 먼저 확인한다. 원격은 공개 `KSG44/board-app`, 이미지는 공개 `gon22/board-app-backend`, `gon22/board-app-frontend`다. GitHub Actions Variable `DOCKERHUB_USERNAME=gon22`, Secret `DOCKERHUB_TOKEN`(Read/Write, Delete 불필요)을 웹 UI에서 설정한다. 토큰은 Git/명령줄/문서에 넣지 않는다.

2026-11-06 사용자가 위 Variable/Secret 등록을 완료했다고 확인했다. Secret 값은 조회하거나 출력하지 않았다. 현재 VM은 종료되어 있으며, 이번 로컬 작업에서는 Git push와 원격 변경, VM 접속, Argo CD 설치를 수행하지 않는다. [Push 전 변경 범위](push-review.md)를 검토한 뒤 별도 승인된 단계에서 진행한다.

Windows PowerShell에서 기존 접속을 확인한다:

```powershell
ssh -p 2221 eevee@127.0.0.1
```

이후 명령은 **Control Plane VM**에서 실행한다. WSL kubectl의 현재 context를 배포 대상으로 사용하지 않는다. v1.29 서버에는 VM의 호환 kubectl을 사용한다(WSL에서 확인된 클라이언트는 v1.37).

```bash
hostname
kubectl config current-context
kubectl cluster-info
kubectl version
kubectl get nodes -o wide
kubectl get nodes -L kubernetes.io/hostname
kubectl get pods -A -o wide
kubectl describe node myserver02
kubectl describe node myserver03
kubectl get ingressclass
kubectl get ingress -A
kubectl get svc -A
kubectl get storageclass
kubectl get csidriver
kubectl get pv
kubectl get pvc -A
curl -I --connect-timeout 5 http://10.0.2.20
```

3노드와 기존 Calico/MetalLB/Ingress가 정상이고 Worker의 메모리/디스크 여유가 있어야 진행한다. Control Plane taint를 제거하지 않는다. `kubectl top`은 Metrics Server가 있을 때만 참고하며 모니터링을 새로 설치하지 않는다. LB의 404는 연결 확인일 뿐 앱 성공이 아니다. Pod에서 GitHub HTTPS, 노드에서 Docker Hub pull이 가능한지도 배포 과정에서 확인한다.

## 2. 이미지 최초 게시 또는 CI 실행

**WSL, 후속 승인 후 실행할 명령:** 기존 테스트를 통과시킨 뒤 변경을 commit/push한다. 아래 명령은 이번 작업에서 실행하지 않는다. 워크플로는 main push와 main의 workflow_dispatch를 지원한다. main 규칙이 bot 직접 push를 허용하는지 확인한다. PAT나 VM 자격증명을 CI에 추가하지 않는다.

```bash
.venv/bin/python backend/manage.py test posts
python3 -m unittest discover -s scripts -p 'test_*.py'
git diff --check
git add .github argocd k8s scripts docs README.md .gitignore
git commit -m "Add Kubernetes deployment and GitOps pipeline"
git push origin main
```

두 Docker Hub 저장소를 Public으로 미리 만든다. CI가 사용할 플랫폼은 `linux/amd64`이며 사전 점검에서 노드 아키텍처가 다르면 워크플로도 맞춘다. 소스 변경 없이 워크플로만 다시 실행하면 기존 SHA 이미지를 재사용한다. 인증/네트워크 오류는 이미지 부재로 간주하지 않고 실패시킨다.

CI 전에 수동 게시해야 한다면 **WSL의 Docker 접근 가능한 터미널**에서:

```bash
SOURCE_SHA=$(git rev-parse HEAD)
IMAGE_TAG="sha-${SOURCE_SHA}"
docker login --username gon22
docker build --platform linux/amd64 -t "gon22/board-app-backend:$IMAGE_TAG" backend
docker build --platform linux/amd64 -t "gon22/board-app-frontend:$IMAGE_TAG" frontend
docker push "gon22/board-app-backend:$IMAGE_TAG"
docker push "gon22/board-app-frontend:$IMAGE_TAG"
python3 scripts/update_images.py "$IMAGE_TAG"
git add k8s/app/Kustomization
git commit -m "Set initial deployment images"
git push origin main
```

수동 최초 빌드도 테스트한 깨끗한 소스 commit에서 수행한다. 이미지 태그를 덮어쓰지 말고 변경 후 새 commit을 만든다. Docker Hub에서 SHA 태그 immutable 정책을 사용할 수 있으면 적용한다. `latest`는 배포에 사용하지 않는다. 현재 `unconfigured`는 의도적인 초기값이며 이 상태로 앱을 배포하지 않는다.

`Kustomization`은 Kustomize가 지원하는 파일명이며 JSON 문법을 사용한다. Python 표준 라이브러리로 두 이미지 태그를 함께 변경하기 위한 선택이며 YAML 라이브러리가 앱에 추가되지 않는다.

## 3. VM 작업 사본과 Namespace

**Control Plane VM:** 기존 다른 프로젝트 폴더를 사용하지 않는다.

```bash
git clone https://github.com/KSG44/board-app.git ~/board-app
cd ~/board-app
KUBE_CONTEXT=$(kubectl config current-context)
kubectl --context "$KUBE_CONTEXT" apply -f k8s/bootstrap/namespace.yaml
python3 scripts/create_secret.py --context "$KUBE_CONTEXT"
```

이미 clone했다면 `git status --short` 확인 후 `git pull --ff-only`만 수행한다. `create_secret.py`는 기존 Secret을 회전시키지 않으며 난수 키를 메모리에서 생성해 kubectl 표준입력으로만 전달한다.

## 4. 스토리지 선택 — 두 가지 중 하나만 적용

### A. 검증한 동적 프로비저너가 있는 경우

`k8s/bootstrap/dynamic/pvc.yaml`의 `REPLACE_WITH_VERIFIED_STORAGECLASS`를 실제 이름으로 바꾼다. 기본 StorageClass 존재만으로 정상 동작한다고 판단하지 않는다. 드라이버의 reclaim policy와 노드 제한도 기록한다.

```bash
kubectl apply --dry-run=server -f k8s/bootstrap/dynamic/pvc.yaml
kubectl apply -f k8s/bootstrap/dynamic/pvc.yaml
```

### B. 사용 가능한 프로비저너가 없는 경우

정적 Local PV를 사용한다. 새 local-path/NFS 시스템을 설치하지 않는다. `myserver02`가 Ready이고 저장공간이 있으면 사용하고, 사용할 수 없으면 `myserver03`을 선택한다. 실제 hostname label 값을 `k8s/bootstrap/local/storage.yaml`의 placeholder에 입력한다.

**선택 Worker VM:**

```bash
sudo install -d -o 10001 -g 10001 -m 0770 /var/lib/board-app/sqlite
df -h /var/lib/board-app/sqlite
ls -ldn /var/lib/board-app/sqlite
```

**Control Plane VM:**

```bash
kubectl apply --dry-run=server -f k8s/bootstrap/local/storage.yaml
kubectl apply -f k8s/bootstrap/local/storage.yaml
```

Local PV는 1Gi, RWO, Retain, nodeAffinity, WaitForFirstConsumer다. 용량 선언이 디렉터리에 디스크 quota를 설정하는 것은 아니다. 노드 장애 시 다른 노드에 데이터가 자동 복제되지 않는다. Pod에 `nodeName`을 지정하지 않는다. WaitForFirstConsumer에서는 소비 Pod가 없을 때 PVC Pending이 정상일 수 있다.

### UID 10001 및 SQLite 쓰기 검증

**Control Plane VM:** 게시된 실제 태그로 점검 Pod의 이미지만 교체한다. 이 Pod는 실제 DB 대신 임시 하위 디렉터리에서 SQLite 트랜잭션을 수행한다. 앱 Backend를 최초 기동하기 전에 실행한다.

```bash
IMAGE_TAG=sha-<40자리_소스_SHA>
kubectl set image --local -f k8s/bootstrap/storage-check.yaml \
  "check=gon22/board-app-backend:$IMAGE_TAG" -o yaml | kubectl apply -f -
kubectl -n board-app wait --for=jsonpath='{.status.phase}'=Succeeded \
  pod/board-app-storage-check --timeout=180s
kubectl -n board-app logs board-app-storage-check
kubectl -n board-app get pvc
kubectl -n board-app delete pod board-app-storage-check
```

성공 로그와 PVC Bound를 모두 확인해야 앱 배포로 진행한다. 실패하면 `describe pod/pvc`, provisioner, nodeAffinity, 소유권과 fsGroup 지원을 확인한다. 이미지의 `/data` 소유권은 볼륨 마운트 후 보장되지 않는다. `chmod 777`을 기본 해결책으로 사용하지 않는다. bootstrap 디렉터리 전체에 재귀 apply하지 않는다.

## 5. 수동 배포와 CRUD 검증

**Control Plane VM:** `k8s/app/ingress.yaml`의 nginx가 실제 IngressClass인지 확인한다. 다른 앱과 host 충돌이 없는지도 확인한다.

```bash
git pull --ff-only
python3 -c 'import json; d=json.load(open("k8s/app/Kustomization")); assert all(i["newTag"].startswith("sha-") and len(i["newTag"]) == 44 for i in d["images"]), "Configure image tags first"'
kubectl kustomize k8s/app > /tmp/board-app-app.yaml
kubectl apply --dry-run=server -f /tmp/board-app-app.yaml
kubectl apply -f /tmp/board-app-app.yaml
kubectl -n board-app rollout status deployment/backend --timeout=300s
kubectl -n board-app rollout status deployment/frontend --timeout=300s
kubectl -n board-app get pods,svc,pvc,ingress -o wide
kubectl -n board-app exec -i deployment/backend \
  -- python - http://frontend < scripts/smoke_test.py
curl -i -H 'Host: board-app.test' http://10.0.2.20/api/health/
```

health probe는 프로세스만 확인한다. DB 기능 합격은 스모크와 브라우저 CRUD로 판정한다. Frontend는 Compose와 달리 Backend readiness를 기다리지 않으며, `backend` Service가 먼저 존재하면 NGINX DNS가 해결된다. 초기 502는 Backend Ready까지 확인한다.

## 6. Windows 브라우저와 NAT

Windows hosts 편집 UI에서 `127.0.0.1 board-app.test`를 추가한다. 새 LoadBalancer나 VirtualBox 네트워크 재설정 없이 기존 SSH 포워딩을 사용한다.

**Windows PowerShell, 유지할 터미널:**

```powershell
ssh -N -o ExitOnForwardFailure=yes -p 2221 `
  -L 127.0.0.1:18080:10.0.2.20:80 eevee@127.0.0.1
```

브라우저는 `http://board-app.test:18080`이다. MetalLB IP가 Windows에서 직접 연결된다고 가정하지 않는다.

VM에서도 LB IP에 연결되지 않으면 **Control Plane VM**에서 실제 Ingress Service를 확인한 뒤:

```bash
kubectl -n <INGRESS_NAMESPACE> port-forward --address 127.0.0.1 \
  svc/<INGRESS_CONTROLLER_SERVICE> 18081:80
```

Windows 터널의 원격 목적지를 `127.0.0.1:18081`로 바꾼다. 이 경로도 Ingress Controller를 통과한다. ingress/service 이름은 사전 점검에서 확인한 값을 쓴다.

작성·상세·수정·삭제를 직접 클릭한다. 브라우저 Origin의 포트와 Django가 받는 Host의 포트가 같아야 한다. Frontend의 `Host $http_host`를 유지한다. 동일 출처 HTTP이므로 CORS/CSRF 예외를 추가하지 않는다. 403이면 실제 전달 헤더와 쿠키를 먼저 확인한다. HTTPS를 도입하려면 현재 Frontend의 X-Forwarded-Proto 처리까지 재설계해야 하며 이번 구성에 포함하지 않는다.

별도 영속성 글을 만든 뒤 Backend Pod만 삭제하여 Deployment가 재생성하게 하고 글이 남는지 확인한다. PVC/Namespace를 삭제하지 않는다. Local PV는 선택 Worker가 계속 필요하다.

## 7. Argo CD 설치와 호환성 게이트

현재 고정 후보는 **v3.4.13**, commit `83ad9cd88fa03ec152b267b371e03ad670c4dd81`이다. 2026-11-06 공식 릴리스에서 지원 중인 가장 낮은 minor 계열의 최신 patch로 확인했다. `version.json`의 검증 상태는 아직 false다. Kubernetes 1.29는 지원 종료됐고 이 Argo CD 계열의 공식 테스트 표에 포함되지 않으므로 설치 성공을 보장하지 않는다. 구현 당시와 설치 시점이 다르면 지원 상태를 다시 확인한다. 지원 종료 후보를 그대로 설치하지 않는다.

**Control Plane VM:** Non-HA를 설치한다. 기존 Helm release/Calico/MetalLB/Ingress를 수정하지 않는다. 1.5~2GiB 이상 추가 여유를 계획하되 실제 스케줄링과 OOM으로 판단한다. 설치 번들의 기본 ClusterRole은 강한 권한을 가지므로 AppProject의 앱 범위 제한과 구분한다.

```bash
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl kustomize argocd/install > /tmp/board-app-argocd.yaml
kubectl apply --server-side --dry-run=server -n argocd -f /tmp/board-app-argocd.yaml
kubectl apply --server-side -n argocd -f /tmp/board-app-argocd.yaml
kubectl -n argocd get deployments,statefulsets,pods -o wide
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=300s
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=300s
kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
```

CRD와 CR을 같은 번들에서 서버 dry-run하면 아직 없는 CRD 때문에 실패할 수 있다. 이번 설치 번들은 설치 자원/CRD이며 Application은 CRD Established 뒤 별도 적용한다. 필드 충돌은 원인을 확인하고 무조건 `--force-conflicts`를 쓰지 않는다. 고정 URL의 원본을 별도 확인할 경우 `sha256sum install.yaml`과 `git hash-object install.yaml`이 `version.json`의 각 해시와 같아야 한다.

기본 일곱 구성요소 모두 Ready이고 로그에 API 불일치가 없어야 진행한다. requests/limits는 Kustomize patch로 지정했으며 실제 RSS/OOM에 따라 조정한다. 호환성 실패 시 중단한다. 구버전 자동 fallback이나 클러스터 업그레이드를 수행하지 않는다.

```bash
kubectl wait --for=condition=Established crd/applications.argoproj.io --timeout=60s
kubectl apply -f argocd/project.yaml
kubectl apply -f argocd/application.yaml
kubectl -n argocd get application board-app
```

감시 경로는 `k8s/app`뿐이다. bootstrap, Secret, Argo 설치 자원은 앱에서 관리하지 않는다. `selfHeal: true`, `prune: false`, 유한 재시도 3회로 설정했다. pruning이 꺼져 있으므로 Git에서 리소스를 제거하면 클러스터 정리는 별도 검토한다. 자동 동기화 후 Synced/Healthy, 실제 이미지, CRUD가 모두 확인되어야 Kubernetes 1.29 검증을 성공으로 기록한다.

UI: **Control Plane VM** 별도 터미널에서:

```bash
kubectl -n argocd port-forward --address 127.0.0.1 svc/argocd-server 18443:443
```

**Windows PowerShell:**

```powershell
ssh -N -o ExitOnForwardFailure=yes -p 2221 `
  -L 127.0.0.1:18443:127.0.0.1:18443 eevee@127.0.0.1
```

`https://localhost:18443`로 접속한다. 초기 관리자 비밀번호는 본인의 VM 터미널에서만 확인하고 UI 로그인 후 변경한다. 키·비밀번호는 공유 로그나 화면 캡처에 남기지 않는다. polling은 30초+jitter 10초이며 실제 배포 지연은 그보다 길 수 있다. CI에서 Argo API 호출·SSH 배포·수동 Sync를 수행하지 않는다.

## 8. CI/CD 증명과 복구

Frontend 문구 한 곳을 수정하고 main에 push한다. 소스 SHA S → 이미지 `sha-S` 2개 → bot commit M → Argo revision M → 실제 Pod 이미지가 연결되어야 한다. S와 M은 다른 것이 정상이다. Github-token push는 push workflow를 재실행하지 않고 경로 필터도 bot 변경을 제외한다. test/build job은 read, promote job만 contents write다. newer source 감지 시 이전 run은 promote를 생략한다. push 경쟁/보호 규칙 오류는 실패로 보고 재실행하며 force push하지 않는다.

```bash
kubectl -n board-app get deployments,pods -o wide
kubectl -n board-app get deploy backend frontend \
  -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.template.spec.containers[*].image}{"\n"}{end}'
kubectl -n board-app get pods \
  -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.status.containerStatuses[*].imageID}{"\n"}{end}'
kubectl -n argocd get application board-app
```

이전 정상 이미지로 복구할 때 `python3 scripts/update_images.py sha-<GOOD_SOURCE_SHA>`로 두 태그를 복원하고 commit/push한다. Kustomization만 변경하면 CI를 다시 빌드하지 않고 Argo가 적용한다. 빌드 도중 들어온 수동 이미지 태그 변경은 `scripts/promote_images.sh`가 보존한다. 이 판단에 쓰는 bot committer email은 저장소 내 변경 의도 구분용이며 권한 검증 수단은 아니다. 자동 동기화 중 `rollout undo`만 사용하면 Git 상태로 되돌아갈 수 있다. 스키마 변경 rollback은 백업과 별도로 검토한다.

진단 명령:

```bash
kubectl -n board-app get events --sort-by=.lastTimestamp
kubectl -n board-app describe pod <POD>
kubectl -n board-app describe pvc board-app-sqlite
kubectl -n board-app logs deployment/backend --tail=100
kubectl -n board-app logs deployment/frontend --tail=100
kubectl -n board-app get endpointslices
```

이미지 오류는 태그/플랫폼/노드 DNS/인증/pull 제한, 502는 Service endpoint/Backend probe, 400은 Allowed Hosts, 403은 Origin/CSRF, Pending은 PVC/affinity/자원, OOM은 limit/RSS를 확인한다. Synced는 앱의 정상 응답을 보장하지 않으므로 Healthy와 CRUD도 확인한다.

SQLite 백업은 실행 중 파일 단순 복사가 아니라 Python sqlite3 backup API를 쓴다. **Control Plane VM:**

```bash
mkdir -p backups
kubectl -n board-app exec -i deployment/backend -- python - <<'PY'
import sqlite3
from pathlib import Path
p = Path('/data/backups')
p.mkdir(exist_ok=True)
with sqlite3.connect('/data/db.sqlite3') as source, sqlite3.connect(p / 'board-app.sqlite3') as target:
    source.backup(target)
    assert target.execute('PRAGMA integrity_check').fetchone() == ('ok',)
print('Backup integrity: ok')
PY
kubectl -n board-app exec deployment/backend -- python -c \
  "import sys; sys.stdout.buffer.write(open('/data/backups/board-app.sqlite3','rb').read())" \
  > backups/board-app.sqlite3
```

이 백업은 승인된 VM 보관 경로에도 별도 보존한다. `backups/`는 Git 제외다. 복원은 Argo 자동 동기화/self-heal을 먼저 중지하고 Backend를 완전히 정지한 후 진행한다. 점검 Pod에 PVC를 마운트해 백업 파일을 복원하고 UID/GID를 확인한 뒤 점검 Pod를 제거한다. Backend를 재기동해 CRUD 확인 후 자동 동기화를 재개한다. Local PV 노드 장애는 해당 노드 복구 또는 검증한 백업으로 수동 복원한다. `down -v`, PVC/PV/Namespace 삭제는 복구 절차가 아니다.

## 참고

- [GitHub GITHUB_TOKEN과 재귀 실행 방지](https://docs.github.com/en/actions/concepts/security/github_token)
- [Docker GitHub Actions](https://docs.docker.com/build/ci/github-actions/)
- [Argo CD 설치와 테스트한 Kubernetes 버전](https://argo-cd.readthedocs.io/en/stable/operator-manual/installation/)
- [Argo CD v3.4.13](https://github.com/argoproj/argo-cd/releases/tag/v3.4.13)
- [Kubernetes Local volume](https://kubernetes.io/docs/concepts/storage/volumes/#local)
- [Django 5.2 CSRF](https://docs.djangoproject.com/en/5.2/howto/csrf/)
