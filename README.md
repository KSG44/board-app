# 클라우드네이티브와운영기술 프로젝트 (과제)

웹 게시판 CRUD

Django 기반 REST API로 게시글 CRUD 기능을 구현하고, Docker와 Kubernetes를 이용해 프론트엔드와 백엔드를 분리하여 배포했습니다.

## 사용한 기술 모음

- **Frontend:** HTML, CSS, JavaScript, NGINX
- **Backend:** Python, Django, Gunicorn
- **Database:** SQLite
- **Infrastructure:** Docker, Kubernetes, NGINX Ingress, MetalLB
- **CI/CD:** GitHub Actions, Docker Hub, Argo CD

## 프로젝트 목표

- 프론트엔드와 백엔드가 분리된 게시판 서비스 개발, 각각을 독립된 서비스로 구성하고, 서로 다른 컨테이너 및 Kubernetes Deployment로 배포
- Git 기반 CI/CD 파이프라인 구성
- 모니터링 기능 구현
- 서버리스 함수 (AWS Lambda 등) 를 활용한 추가 기능 구현

## 구현 기능

- 프론트엔드와 백엔드가 분리된 게시판 서비스 개발, 각각을 독립된 서비스로 구성하고, 서로 다른 컨테이너 및 Kubernetes Deployment로 배포
- Git 기반 CI/CD 파이프라인 구성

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
