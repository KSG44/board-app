"""Exercise the real promotion script using disposable local Git repositories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PromoteImagesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='board-app-promotion-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.remote = self.base / 'local-origin.git'
        self.work = self.base / 'work'
        self.work.mkdir()
        self.env = {
            **os.environ,
            'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_CONFIG_GLOBAL': os.devnull,
        }
        self.git('init', '--bare', str(self.remote))
        self.git('init', '-b', 'main')
        for relative in ['scripts/update_images.py', 'scripts/promote_images.sh', 'k8s/app/Kustomization']:
            target = self.work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / relative, target)
        # Tests must remain independent of whichever SHA is deployed in Git.
        images_path = self.work / 'k8s/app/Kustomization'
        data = json.loads(images_path.read_text())
        for image in data['images']:
            image['newTag'] = 'unconfigured'
        images_path.write_text(json.dumps(data))
        (self.work / 'frontend').mkdir()
        (self.work / 'frontend/index.html').write_text('source 1')
        self.source = self.commit('Source 1')
        self.git('remote', 'add', 'origin', str(self.remote))
        self.git('push', '-u', 'origin', 'main')

    def git(self, *args, cwd=None):
        result = subprocess.run(
            ['git', *args], cwd=cwd or self.work, env=self.env,
            check=True, capture_output=True, text=True,
        )
        return result.stdout.strip()

    def commit(self, message):
        self.git('add', '.')
        self.git('-c', 'user.name=Local Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def promote(self, source=None, check=True):
        return subprocess.run(
            ['bash', 'scripts/promote_images.sh'], cwd=self.work,
            env={**self.env, 'SOURCE_SHA': self.source if source is None else source},
            check=check, capture_output=True, text=True,
        )

    def tags(self):
        data = json.loads((self.work / 'k8s/app/Kustomization').read_text())
        return {image['newTag'] for image in data['images']}

    def test_publishes_one_commit_with_both_tags(self):
        self.promote()
        self.assertEqual(self.tags(), {'sha-' + self.source})
        self.assertEqual(self.git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD'),
                         'k8s/app/Kustomization')
        self.assertEqual(self.git('rev-parse', 'HEAD'),
                         self.git('--git-dir', str(self.remote), 'rev-parse', 'main'))

    def test_retry_after_bot_commit_does_not_add_commit(self):
        self.promote()
        before = self.git('rev-parse', 'HEAD')
        result = self.promote()
        self.assertIn('Already promoted', result.stdout)
        self.assertEqual(self.git('rev-parse', 'HEAD'), before)

    def test_newer_source_on_origin_is_not_overwritten(self):
        other = self.base / 'other'
        self.git('clone', '--branch', 'main', str(self.remote), str(other))
        (other / 'frontend/index.html').write_text('source 2')
        self.git('add', '.', cwd=other)
        self.git('-c', 'user.name=Local Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-m', 'Source 2', cwd=other)
        self.git('push', 'origin', 'main', cwd=other)
        result = self.promote()
        self.assertIn('Newer source', result.stdout)
        self.assertEqual(self.tags(), {'unconfigured'})

    def test_documentation_only_commit_allows_promotion(self):
        (self.work / 'README.md').write_text('documentation only')
        self.commit('Document deployment')
        self.git('push')
        self.promote()
        self.assertEqual(self.tags(), {'sha-' + self.source})

    def test_manual_tag_change_is_preserved(self):
        self.promote()
        path = self.work / 'k8s/app/Kustomization'
        data = json.loads(path.read_text())
        for image in data['images']:
            image['newTag'] = 'sha-' + '0' * 40
        path.write_text(json.dumps(data))
        rollback = self.commit('Restore verified images')
        self.git('push')
        result = self.promote()
        self.assertIn('manual image-tag change', result.stdout)
        self.assertEqual(self.tags(), {'sha-' + '0' * 40})
        self.assertEqual(self.git('rev-parse', 'HEAD'), rollback)

    def test_rejected_push_fails_without_changing_origin(self):
        hook = self.remote / 'hooks/pre-receive'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        result = self.promote(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git('--git-dir', str(self.remote), 'rev-parse', 'main'), self.source)

    def test_invalid_source_is_rejected_before_promotion(self):
        result = self.promote('not-a-sha', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.source)


if __name__ == '__main__':
    unittest.main()
