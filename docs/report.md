# Cloud Computing Final Project: Board App

**Status: implementation draft, not a completed deployment report.**

Repository: https://github.com/KSG44/board-app

Images: gon22/board-app-frontend and gon22/board-app-backend (public publication planned).

## 1. Goal and assessment

The project provides a board CRUD application (70 points) and a GitHub Actions plus Argo CD delivery pipeline (30 points). Monitoring, serverless functions, authentication, UI redesign and database migration are excluded.

## 2. Application and architecture

The existing application is reused: Python 3.12, Django 5.2.17, Gunicorn 26.2.0, SQLite, static HTML/CSS/JavaScript and NGINX. There are no Node build tools, Django REST Framework or CORS dependencies.

Request path: Windows browser -> SSH tunnel -> existing NGINX Ingress -> frontend ClusterIP:80 -> frontend NGINX -> backend ClusterIP:8000 -> Django/Gunicorn -> SQLite PVC.

Frontend and backend use separate Deployments in namespace board-app. The backend has one replica, the Recreate strategy and one Gunicorn worker. Recreate intentionally introduces a short outage rather than overlapping application instances during normal updates. The control-plane NoSchedule taint is retained.

All API requests remain same-origin. The frontend forwards the original Host including the port. Django CSRF protection, cookie/token handling, input validation and textContent rendering are retained. The API and data model are unchanged. The process health endpoint does not prove database availability; CRUD tests provide that evidence.

## 3. Storage and configuration

The PVC mounts the entire /data directory, including SQLite journal files. The backend runs as UID/GID 10001 with fsGroup 10001. A storage-check Pod performs a real SQLite transaction in a disposable subdirectory before application deployment.

An existing dynamic StorageClass is reused only after provisioning, mounting and writing succeed. Otherwise a static Local PV is prepared on a verified Worker: 1Gi, ReadWriteOnce, Retain, nodeAffinity and WaitForFirstConsumer. Local data does not automatically move to another node after node failure. A capacity declaration does not enforce a directory quota.

Namespace, PVC, PV and StorageClass are bootstrapped separately from the Argo-managed application. The Django key is generated in memory and supplied to kubectl through stdin. It is neither stored in Git nor printed. Existing keys are not silently rotated.

## 4. CI and image promotion

The main push pipeline uses three jobs: test, build-push and update-manifests. Tests run before image publication. Frontend and backend images use the same full source SHA tag: sha-S. Both publications must succeed before a single bot commit updates both image tags.

The registry owner is gon22. DOCKERHUB_USERNAME is a GitHub Variable and DOCKERHUB_TOKEN is a Secret with read/write permission. GitHub supplies GITHUB_TOKEN. Only the promotion job has contents:write. VM SSH keys, kubeconfig and Argo credentials are not required by CI.

The user confirmed that the Variable and Secret are registered. Their values were not read. This local phase performs no GitHub push, registry publication or remote configuration changes.

Actions are pinned to verified commit SHAs. Runs are serialized. A newer source or deployment change prevents an older run from promoting. A manual tag-only rollback made during a build is also preserved. Push conflicts fail without force-pushing. Existing SHA images are reused. Registry-side immutable tag protection is recommended.

GITHUB_TOKEN pushes do not trigger another push workflow. Path filters additionally skip deployment/document-only image rebuilds. Source commit S and deployment bot commit M are distinct: S -> image sha-S -> commit M -> Argo revision M -> Pod imageID.

## 5. CD and version constraints

Argo CD watches main at k8s/app. It uses automatic sync, self-healing, pruning disabled and three bounded retries. An AppProject restricts the repository, destination namespace and application resource kinds. Persistent storage and installation resources are outside that application.

The pinned non-HA installation candidate is Argo CD v3.4.13 at commit 83ad9cd88fa03ec152b267b371e03ad670c4dd81. Its official upstream installation file and the local resource/polling patches were rendered offline. Resource requests are initial estimates, not a guarantee of adequate VM capacity.

Kubernetes 1.29 is end-of-life and is outside this Argo CD series' official tested-version matrix. Compatibility remains unverified. Server dry-run, all Argo components, reconciliation and real CRUD must pass on the VM cluster. Failure stops the installation stage; no unapproved downgrade, cluster reset or infrastructure reinstall is performed.

The Argo UI is reached with a VM-local port-forward plus a Windows SSH tunnel. Git polling is 30 seconds plus up to 10 seconds jitter; total deployment latency can be longer. No public webhook or extra LoadBalancer is required.

## 6. Verification available at implementation time

The existing Django test suite passes all 11 tests. Django system checks and the migration drift check pass. The helpers and actual promotion shell have 14 standard-library regression tests using mocks or disposable local Git repositories. They cover pair promotion, retries, newer source, documentation-only changes, manual rollback preservation and rejected pushes. The application manifests render with Kustomize. YAML and workflow shell syntax are checked locally. Compose configuration validation passes with Compose v5.5.1.

The official Argo installation blob matches Git object 1631a5d5117cb244d4563fd22ab9d508edc5a133. Its SHA256 is 2904fe432572425803e6519d59ded69f79ce0b1da38c4952c5989b83051bb445. The installation with local patches renders offline.

Local Semgrep rules check CSRF exemptions, eval, innerHTML assignment, subprocess shell execution and DEBUG=True. This limited scan is not a complete security audit.

Docker socket access is unavailable in the implementation environment. The VirtualBox cluster is powered off; this local phase deliberately makes no VM connections or cluster API calls. GitHub repository visibility and action release SHAs were read through the connected GitHub tool in the previous implementation phase. Docker image builds, image publication, live Actions runs, VM storage/network behavior, Argo installation, real browser CRUD and end-to-end delivery are NOT verified in this report.

The base Python and NGINX image references remain moving tags. Their digests must be recorded and pinned when registry access is available, before reproducibility is claimed. No unverified digest has been invented.

## 7. Evidence to add after VM verification

- Verified node versions, memory, disk and architecture; selected IngressClass.
- StorageClass/provisioner or Local PV Worker and ownership; successful PVC write check.
- Browser CRUD and CSRF results through the Ingress.
- Persistence after backend Pod replacement and after VM restart.
- Source commit S, two Docker Hub sha-S tags, Actions run URL and bot commit M.
- Argo Synced/Healthy at M and actual Pod imageIDs.
- Measured CI time, synchronization delay and Recreate interruption.
- Successful Git-based rollback and SQLite backup integrity check.

These are pending evidence fields, not successful deployment claims. Screenshots must exclude keys, tokens, passwords and authorization headers.

## 8. Recovery and limitations

For an image regression, restore both previously verified image tags in Git and let Argo reconcile. A rollout undo alone can be overwritten by self-healing. Schema changes require separate migration and backup review.

Use sqlite3's backup API and integrity_check rather than copying a running database file. Preserve a backup outside the PVC. For restore, suspend automated sync/self-healing, stop the backend completely, restore through a maintenance Pod with the correct ownership, remove that Pod, restart and verify CRUD before resuming automation.

The deployment is an HTTP classroom demonstration, not a production service. It has no authentication, no high availability, one SQLite writer instance and a brief Recreate outage. Local PV operation additionally depends on one Worker. Existing Helm, Calico, MetalLB, Ingress and unrelated projects are retained.

## 9. Demonstration and reproduction

During a five-minute demonstration, push a prepared frontend text change, demonstrate CRUD while CI runs, show the two published images and bot commit, observe automatic Argo synchronization, then refresh the browser and confirm existing data. Use a previous successful run only as clearly identified fallback evidence.

Detailed environment-specific commands are in docs/deployment.md. The timed script and evidence checklist are in docs/demo.md. Complete the pending verification evidence before exporting a final submission PDF.

## 10. Official references

- https://docs.github.com/en/actions/concepts/security/github_token
- https://docs.docker.com/build/ci/github-actions/
- https://argo-cd.readthedocs.io/en/stable/operator-manual/installation/
- https://github.com/argoproj/argo-cd/releases/tag/v3.4.13
- https://kubernetes.io/docs/concepts/storage/volumes/#local
- https://docs.djangoproject.com/en/5.2/howto/csrf/
