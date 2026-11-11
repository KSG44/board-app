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
├── argocd/              # Argo CD 설정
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
├── k8s/                 # Kubernetes 리소스
├── scripts/             # 테스트 및 설정 스크립트
├── docs/                # 프로젝트 문서
├── compose.yaml
└── README.md
```