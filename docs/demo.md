# 5분 시연

## 시작 전

- 3대 VM을 켜고 모든 노드 Ready, 기존 인프라, PVC Bound 확인.
- Backend/Frontend Ready, Argo CD Synced/Healthy, 마지막 정상 SHA 기록.
- Windows hosts의 board-app.test, 앱/Argo SSH 터널 연결.
- 브라우저 게시판·GitHub Actions·Git 변경내역·Argo UI 탭과 VM 터미널 준비.
- Secret/비밀번호/환경변수 화면은 닫고 캡처에서 제외.
- 데이터 유지 확인용 게시글 1개, 단순 문구 변경 1개 준비.
- 캐시가 있는 실제 CI 시간을 측정한다. 제한 시간 내 완료를 보장하지 않는다.

## 진행

| 시간 | 내용 | 증거 |
| --- | --- | --- |
| 0:00~0:25 | 브라우저 → Ingress → Frontend → Backend → PVC 설명 | 별도 Deployment/Service |
| 0:25~0:45 | frontend/index.html 문구 변경 commit/main push | 소스 SHA S |
| 0:45~2:10 | 글 작성 → 목록/상세 → 수정 → 삭제 | CRUD 70점 |
| 2:10~2:55 | 테스트/두 이미지 push/bot commit 확인 | Docker Hub sha-S, Git commit M |
| 2:55~3:50 | 자동 동기화와 새 Pod 확인 | Argo revision M, Synced/Healthy |
| 3:50~4:30 | 새로고침으로 문구 변경 및 기존 글 유지 | 실제 배포/영속성 |
| 4:30~5:00 | Backend 1 replica/Recreate와 제한사항 설명 | 배포 설정, 보고서 |

수동 Sync/apply를 실행하지 않은 상태로 E2E 성공을 증명한다. CI가 오래 걸리면 시연 직전 push한 실행을 이어 보여주고 이를 명확히 설명한다. 실패하면 직전 성공 기록을 보조 증거로 쓰되 현재 실행 성공과 혼동하지 않는다.

## VM 터미널에서 보여줄 명령

```bash
kubectl -n board-app get deploy,pods,svc,pvc,ingress -o wide
kubectl -n board-app get deploy backend -o jsonpath='{.spec.replicas}{" "}{.spec.strategy.type}{"\n"}'
kubectl -n board-app get deploy backend frontend \
  -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.template.spec.containers[*].image}{"\n"}{end}'
kubectl -n argocd get application board-app
```

## 별도 리허설

1. CSRF 없는 쓰기 거부와 기존 Django 테스트 통과 기록 확보.
2. Backend Pod 교체 후 게시글 유지.
3. VM 정상 종료/재기동 후 게시글 유지 및 터널 재연결.
4. Git에서 이전 정상 이미지 SHA로 복구 후 CRUD 확인.
5. 실패한 테스트에서 배포 태그가 변경되지 않는지 확인.
6. CI 소요시간, 자동 동기화 지연, Recreate 중단시간 실측.

## 제출 체크

- [ ] CRUD 브라우저 캡처
- [ ] GitHub Actions 세 job 성공 캡처
- [ ] Docker Hub 공개 이미지 2개 및 sha-S 태그
- [ ] bot commit M과 이미지 태그 diff
- [ ] Argo Synced/Healthy 및 revision M
- [ ] 실제 Pod imageID/재생성/데이터 유지
- [ ] 소스 SHA S와 배포 commit M 구분
- [ ] PDF의 미검증 항목을 실제 결과로 교체
- [ ] PDF 열람/페이지/링크/비밀값 점검
