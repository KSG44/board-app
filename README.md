# Board App

클라우드 네이티브 수업의 기말 프로젝트로 제작한 간단한 웹 게시판입니다.

Django 기반 REST API로 게시글 CRUD 기능을 구현하고, Docker와 Kubernetes를 이용해 프론트엔드와 백엔드를 분리하여 배포했습니다.

## 기술 스택

- **Frontend:** HTML, CSS, JavaScript, NGINX
- **Backend:** Python, Django, Gunicorn
- **Database:** SQLite
- **Infrastructure:** Docker, Kubernetes, NGINX Ingress, MetalLB
- **CI/CD:** GitHub Actions, Docker Hub, Argo CD

## 구현 기능

- 게시글 작성, 조회, 수정, 삭제 (CRUD)
- Docker 기반 프론트엔드·백엔드 컨테이너 분리
- Kubernetes Deployment 및 Service 구성
- PV/PVC를 이용한 데이터 영속성
- GitHub Actions와 Argo CD를 이용한 자동 배포

## 프로젝트 구조

```text
board-app/
├── .github/
│   └── workflows/       # GitHub Actions
├── argocd/              # Argo CD 설치, Application, AppProject
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── config/          # Django 설정
│   └── posts/           # 게시글 모델, API, 테스트
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── index.html
│   ├── style.css
│   └── app.js
├── k8s/
│   ├── app/             # 애플리케이션 및 이미지 태그
│   └── bootstrap/       # 네임스페이스와 SQLite용 Local PV/PVC
├── scripts/             # Kubernetes Secret 생성 스크립트
├── compose.yaml
└── README.md
```

## 자동 배포

`main`에 코드가 Push되거나 워크플로를 수동으로 실행하면 Django 테스트와 설정 검사, Kustomize 매니페스트 생성을 수행합니다. `main`에서 검사를 통과하면 GitHub Actions가 프론트엔드와 백엔드 이미지를 같은 Git SHA 태그로 Docker Hub에 게시합니다.

두 이미지가 모두 게시되고 배포할 커밋이 유효하면, 워크플로가 `k8s/app/Kustomization`의 두 이미지 태그를 한 커밋으로 갱신합니다. Argo CD가 `main`을 감시해 변경을 동기화하며, SQLite 데이터는 Local PV/PVC에 저장됩니다.
