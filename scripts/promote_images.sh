#!/usr/bin/env bash
# Called only in the disposable Actions checkout; tests use local temporary repos.
set -euo pipefail

if [[ ! ${SOURCE_SHA:-} =~ ^[0-9a-f]{40}$ ]]; then
  echo 'SOURCE_SHA must be a full lowercase Git SHA' >&2
  exit 1
fi

git fetch origin main
git merge --ff-only origin/main
git merge-base --is-ancestor "$SOURCE_SHA" HEAD

if ! git diff --quiet "$SOURCE_SHA" HEAD -- . ':!k8s/app/Kustomization' ':!docs/**' ':!README.md'; then
  echo 'Newer source or deployment changes exist; skip this promotion.'
  exit 0
fi

# A manual tag-only rollback must survive a previously started build.
# Bot commits are allowed so retries after a successful promotion remain no-ops.
bot_email='41898282+github-actions[bot]@users.noreply.github.com'
authors=$(git log --format='%ce' "$SOURCE_SHA"..HEAD -- k8s/app/Kustomization)
if [[ -n "$authors" ]] && printf '%s\n' "$authors" | grep -vFx "$bot_email" > /dev/null; then
  echo 'A manual image-tag change exists; preserve it and skip this promotion.'
  exit 0
fi

python3 scripts/update_images.py "sha-$SOURCE_SHA"
if git diff --quiet -- k8s/app/Kustomization; then
  echo 'Already promoted.'
  exit 0
fi
git config user.name 'github-actions[bot]'
git config user.email "$bot_email"
git add k8s/app/Kustomization
git commit -m "Deploy images from $SOURCE_SHA"
git push origin HEAD:main
