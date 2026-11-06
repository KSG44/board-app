import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

import create_secret


class CreateSecretTests(unittest.TestCase):
    @patch('create_secret.subprocess.run')
    def test_existing_key_is_not_read_or_rotated(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, 'secret/board-app-secret\n', '')
        with patch('sys.argv', ['create_secret.py', '--context', 'verified-vm']), contextlib.redirect_stdout(io.StringIO()):
            create_secret.main()
        self.assertEqual(run.call_count, 1)
        self.assertIn('verified-vm', run.call_args.args[0])
        self.assertEqual(run.call_args.args[0][-2:], ['-o', 'name'])

    @patch('create_secret.subprocess.run')
    def test_new_key_uses_stdin_and_is_not_printed(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, '', '')
        output = io.StringIO()
        with patch('sys.argv', ['create_secret.py', '--context', 'verified-vm']), contextlib.redirect_stdout(output):
            create_secret.main()
        self.assertEqual(run.call_count, 2)
        args, kwargs = run.call_args
        manifest = json.loads(kwargs['input'])
        token = manifest['stringData']['DJANGO_SECRET_KEY']
        self.assertGreaterEqual(len(token), 50)
        self.assertNotIn(token, output.getvalue())
        self.assertNotIn(token, args[0])
        self.assertEqual(args[0], ['kubectl', '--context', 'verified-vm', '-n', 'board-app', 'create', '-f', '-'])
        self.assertEqual(manifest['metadata']['namespace'], 'board-app')

    @patch('create_secret.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'kubectl'))
    def test_cluster_failure_stops_without_creating_key(self, run):
        with patch('sys.argv', ['create_secret.py', '--context', 'verified-vm']):
            with self.assertRaises(subprocess.CalledProcessError):
                create_secret.main()
        self.assertEqual(run.call_count, 1)


if __name__ == '__main__':
    unittest.main()
