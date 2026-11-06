# 최소 클라우드 게시판

대학 클라우드 컴퓨팅 기말 과제용 게시판입니다. Python 3.12 / Django 5.2 LTS / Gunicorn, HTML·CSS·Vanilla JavaScript / NGINX, SQLite를 사용합니다. Django REST Framework, Node 빌드 도구, CORS 라이브러리는 사용하지 않습니다.

브라우저 → NGINX(8080) → `/api/` 요청만 Gunicorn(8000) → SQLite(`/data/db.sqlite3`) 흐름입니다. 프론트엔드와 API는 동일 출처로 제공되고 Django CSRF 보호를 적용합니다. 로그인 없이 누구나 글을 작성·수정·삭제하는 수업 시연용 서비스입니다.

## 로컬 실행

Docker Engine과 Docker Compose v2 이상이 필요합니다.

```bash
cd ~/projects/board-app
docker compose up --build -d
docker compose ps
```

브라우저에서 **http://localhost:8080**에 접속합니다. 백엔드는 시작할 때 마이그레이션을 적용하며, 상태 확인이 성공하면 프론트엔드가 시작됩니다. 백엔드 포트는 호스트에 공개하지 않습니다. 기본 프론트엔드 포트는 로컬 인터페이스에만 바인딩합니다.

```bash
docker compose logs --tail=50 backend frontend
docker compose down
```

`docker compose down` 후 다시 실행해도 `board-app_sqlite-data` 이름의 볼륨에 게시글이 남습니다. **`docker compose down -v`는 게시글을 포함한 볼륨을 삭제하므로 초기화할 때만 실행하세요.** 다른 프로젝트와 충돌하지 않도록 Compose 프로젝트 이름은 `board-app`으로 지정했습니다.

## CRUD 테스트

화면에서 다음 순서로 확인합니다.

1. 글 작성 → 제목·내용 입력 → 저장.
2. 목록에서 제목 클릭 → 상세 내용 확인.
3. 수정 → 제목·내용 변경 → 저장 → 변경 확인.
4. 삭제 → 확인 → 목록에서 사라지는지 확인.
5. 별도 글을 작성한 후 `docker compose down`과 `docker compose up -d`를 실행해 데이터 유지 확인.

표준 라이브러리만 사용하는 HTTP 테스트도 제공합니다. 테스트는 새 게시글 1개를 작성하고 수정한 뒤 삭제하며 기존 게시글은 건드리지 않습니다.

```bash
python3 scripts/smoke_test.py
# 다른 접속 주소를 사용할 경우
python3 scripts/smoke_test.py http://localhost:8080
```

Django 자동 테스트(CRUD, 검증, CSRF, 오류 응답):

```bash
docker compose exec backend python manage.py test posts
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec frontend nginx -t
```

API 계약:

| 메서드 | 경로 | 응답 |
| --- | --- | --- |
| GET | `/api/posts/` | `200 {"posts": [...]}` (최신순) |
| GET | `/api/posts/<id>/` | `200` 게시글 객체 |
| POST | `/api/posts/` | `201` 생성된 객체, `Location` 헤더 |
| PUT | `/api/posts/<id>/` | `200` 수정된 객체 |
| DELETE | `/api/posts/<id>/` | `204` (본문 없음) |
| GET | `/api/csrf/` | `200 {"csrfToken": "..."}` 및 CSRF 쿠키 |
| GET | `/api/health/` | `200 {"status": "ok"}` (프로세스 상태) |

POST/PUT 본문은 `{"title": "제목", "content": "내용"}`입니다. 두 필드는 필수 문자열이며 양 끝 공백을 제거한 뒤 제목은 1~200자, 내용은 1~10,000자로 제한합니다. 게시글 객체는 `id`, `title`, `content`, `created_at`, `updated_at`을 포함합니다. 시간은 ISO 8601로 전달하고 브라우저에서 로컬 시간으로 표시합니다. PUT은 두 필드 전체를 전달하는 수정입니다. PATCH는 지원하지 않습니다.

잘못된 입력은 400, CSRF 실패는 403, 없는 글은 404, 허용하지 않는 메서드는 405, JSON 이외의 본문 형식은 415를 반환합니다. Django의 본문 크기 초과는 413 JSON으로 반환하고, NGINX는 128 KiB 초과 요청을 자체 413 응답으로 거부합니다. API 오류 형식은 `{"error": "설명"}`입니다. 프론트엔드는 게시글을 `textContent`로 표시합니다.

curl로 작성하기(쿠키 파일은 임시 디렉터리에 생성):

```bash
cookie_file=$(mktemp)
csrf_token=$(curl -fsS -c "$cookie_file" http://localhost:8080/api/csrf/ | python3 -c 'import json,sys; print(json.load(sys.stdin)["csrfToken"])')
curl -i -b "$cookie_file" -H "X-CSRFToken: $csrf_token" \
  -H 'Content-Type: application/json' \
  -d '{"title":"첫 글","content":"안녕하세요"}' \
  http://localhost:8080/api/posts/
rm "$cookie_file"
```

## 디렉터리 구조

```text
board-app/
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt       # 직접·전이 의존성 버전 고정
│   ├── manage.py
│   ├── config/                # 설정, URL, WSGI
│   └── posts/
│       ├── models.py          # 게시글 모델
│       ├── views.py           # JSON API와 검증
│       ├── tests.py
│       └── migrations/0001_initial.py
├── frontend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── nginx.conf             # 정적 파일 + /api/ 프록시
│   ├── index.html
│   ├── style.css
│   └── app.js                 # fetch CRUD
├── scripts/smoke_test.py
├── compose.yaml
├── .gitignore
└── README.md
```

Docker 없이 Django 테스트만 실행하려면 시스템 Python 대신 프로젝트 가상환경을 사용합니다.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python backend/manage.py test posts
```

## Kubernetes와 CI/CD

Kubernetes 매니페스트, GitHub Actions 워크플로와 Argo CD 설정을 추가했습니다. **실제 VM 배포와 이미지 업로드는 아직 검증하지 않았습니다.** 기존 CRUD 코드와 Compose 동작을 재사용합니다.

- 저장소: [KSG44/board-app](https://github.com/KSG44/board-app).
- 공개 이미지: `gon22/board-app-frontend`, `gon22/board-app-backend`.
- main push → Django 테스트 → 이미지 2개 업로드 → Git 이미지 태그 갱신 → Argo CD 자동 동기화.
- 배포 버전은 `sha-<전체 소스 SHA>`이며 `latest`를 사용하지 않습니다.
- [환경별 배포 절차와 장애 복구](docs/deployment.md), [5분 시연](docs/demo.md), [보고서 초안](docs/report.md), [PDF 초안](docs/report.pdf)을 확인하세요.
- [Push 전 변경 범위](docs/push-review.md)를 먼저 검토합니다. 현재 단계에서는 원격 변경과 VM 배포를 수행하지 않습니다.

```mermaid
flowchart LR
    Browser[Windows 브라우저] --> Tunnel[SSH 터널]
    Tunnel --> Ingress[기존 NGINX Ingress]
    Ingress --> Frontend[frontend Service / NGINX Deployment]
    Frontend --> Backend[backend Service / Django Deployment]
    Backend --> PVC[PVC / SQLite]
    GitHub[main push] --> CI[GitHub Actions]
    CI --> Hub[Docker Hub 이미지 2개]
    CI --> Tags[Git 이미지 태그 갱신]
    Tags --> Argo[Argo CD]
    Argo --> Frontend
    Argo --> Backend
```

배포 시 다음 조건을 유지합니다.

- 프론트엔드: 별도 Deployment와 Service(80), NGINX 제공.
- 백엔드: 별도 Deployment와 `backend` 이름의 Service(8000), **replicas: 1**, Gunicorn worker 1개 유지. 현재 NGINX의 `backend:8000` 주소를 그대로 사용합니다.
- 백엔드 PVC를 `/data`에 마운트하고 `DATABASE_PATH=/data/db.sqlite3`을 유지합니다. SQLite 파일뿐 아니라 저널 파일도 같은 PVC에 기록합니다.
- 업데이트 전략은 **Recreate**를 사용해 롤링 업데이트 중 SQLite를 사용하는 파드가 겹치지 않게 합니다.
- 백엔드 컨테이너 사용자 UID는 10001입니다. PVC에 쓰기 권한을 주도록 Pod의 `runAsUser`/`fsGroup`과 스토리지 드라이버의 권한 지원을 확인해야 합니다. Compose는 이미지의 `/data` 소유권을 새 named volume에 복사합니다.
- VirtualBox 3노드 환경에서는 PVC의 StorageClass와 노드 이동 시 데이터 접근 가능 여부를 확인합니다. 단일 노드에 묶인 로컬 볼륨은 노드 장애 시 자동으로 다른 노드에서 사용할 수 없습니다.
- `DJANGO_ALLOWED_HOSTS`에 실제 서비스 도메인/IP와 상태 확인 주소를 명시합니다. 외부 HTTPS를 도입하면 프록시와 CSRF의 HTTPS 설정도 맞춰야 합니다.
- `DJANGO_SECRET_KEY`는 환경 변수로 주입할 수 있습니다. 미설정 시 프로세스 시작 시 임시 키를 생성합니다. 현재 세션·로그인을 사용하지 않으며, 이후 서명 데이터나 인증을 추가하면 고정된 키를 Secret으로 주입해야 합니다.

SQLite를 공유하는 백엔드 다중 Replica 확장은 이번 설계 대상이 아닙니다.

`k8s/app`만 Argo CD가 감시합니다. Namespace·스토리지·Secret은 먼저 별도로 준비합니다. 스토리지는 `k8s/bootstrap/dynamic` 또는 `local` 중 검증한 하나만 적용하며, placeholder가 남은 설정을 배포하지 않습니다. 처음에는 이미지 태그가 `unconfigured`이므로 CI 게시 또는 수동 최초 게시 후 실제 SHA 태그로 변경해야 합니다.

GitHub 설정에는 Variable `DOCKERHUB_USERNAME=gon22`와 Secret `DOCKERHUB_TOKEN`이 필요합니다. 실제 토큰·Django 키·kubeconfig를 저장소에 넣지 않습니다. Kubernetes 1.29와 Argo CD v3.4.13 조합은 실제 VM 검증을 통과해야 하며, 실패 시 기존 인프라를 변경하지 않고 중단합니다.

## 구현 참고

- [Django 5.2 CSRF 공식 문서](https://docs.djangoproject.com/en/5.2/howto/csrf/)
- [Django 5.2 SQLite 공식 문서](https://docs.djangoproject.com/en/5.2/ref/databases/#sqlite-notes)
- [Gunicorn 공식 실행 문서](https://gunicorn.org/run/)

## 기존 CRUD 단계의 검증 기록

- Docker Compose로 프론트엔드·백엔드 이미지 빌드 및 기동 성공, 백엔드 healthcheck 정상.
- Python 3.12 / Django 5.2.17 / Gunicorn 26.2.0 확인.
- Django 자동 테스트 11개 통과(로컬 가상환경과 백엔드 컨테이너).
- NGINX를 경유한 HTTP CRUD 테스트 통과(CSRF 토큰과 쿠키 포함).
- NGINX의 HTML·CSS·JavaScript 제공과 API 프록시 확인, `nginx -t` 통과.
- `docker compose down` → `up -d` 후 SQLite 게시글 유지 확인, 확인용 게시글 삭제.
- Django `check`, 마이그레이션 누락 검사, Compose 구성 검증, JavaScript 구문 검사 통과.
- Semgrep 로컬 규칙 5개(CSRF 면제, eval, innerHTML, shell 실행, DEBUG 설정)로 Python/JavaScript 12개 파일 검사: 탐지 없음. 전체 보안 감사나 외부 규칙 모음 검사는 수행하지 않았습니다.
- 실제 브라우저에서 클릭하는 수동 UI 검증은 수행하지 않았습니다.

이 기록의 Compose/HTTP/볼륨 검증은 이전 CRUD 단계의 결과입니다. 최신 구현에서 실제 수행한 검사는 [검증 기록](docs/verification.md)에 별도로 기록합니다. VM 스토리지·NAT·Argo 호환성·자동 배포 E2E와 최종 보고서 증거 확보는 후속 환경 검증으로 남아 있습니다.
