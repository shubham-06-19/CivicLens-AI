"""Offline tests; no server, models, credentials or downloaded data required."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('load_demo', Path(__file__).with_name('load-demo.py'))
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.loader = demo.Loader.__new__(demo.Loader)
        self.loader.args = argparse.Namespace(state=self.root / 'state.json', input_root=self.root, download_inputs=False)
        self.loader.state = {'run': 'unit-only'}

    def test_loopback_only_and_no_credentials_in_url(self):
        self.assertEqual(demo.local_url('http://localhost:5173/'), 'http://localhost:5173')
        for value in ('https://example.org', 'http://user:secret@localhost', 'http://localhost?token=x', 'http://localhost#fragment'):
            with self.assertRaises(ValueError):
                demo.local_url(value)

    def test_environment_parser_does_not_execute_shell(self):
        path = self.root / '.env'
        path.write_text('# comment\nA="literal"\nB=$(do-not-execute)\n')
        self.assertEqual(demo.read_env(path), {'A': 'literal', 'B': '$(do-not-execute)'})

    def test_exact_source_checksum_required(self):
        path = self.root / 'example.jpg'
        path.write_bytes(b'unit fixture, not evidence')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(demo.checked_bytes(path, digest), path.read_bytes())
        with self.assertRaises(ValueError):
            demo.checked_bytes(path, '0' * 64)

    def test_missing_input_is_actionable(self):
        with self.assertRaisesRegex(RuntimeError, '--download-inputs'):
            self.loader.source({'file': 'missing.jpg', 'sha256': '0' * 64}, 'nutrition')

    def test_download_checksum_rejection_does_not_save(self):
        self.loader.args.download_inputs = True
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'not approved'
        with patch.object(demo.urllib.request, 'urlopen', return_value=response):
            with self.assertRaises(ValueError):
                self.loader.source({'file': 'sample.jpg', 'sha256': '0' * 64}, 'nutrition')
        self.assertFalse((self.root / 'nutrition/sample.jpg').exists())

    def test_once_writes_private_checkpoint_and_does_not_repeat(self):
        action = Mock(return_value='saved-id')
        self.assertEqual(self.loader.once('id', action), 'saved-id')
        self.assertEqual(self.loader.once('id', action), 'saved-id')
        action.assert_called_once()
        self.assertEqual(json.loads(self.loader.args.state.read_text())['id'], 'saved-id')
        self.assertEqual(self.loader.args.state.stat().st_mode & 0o777, 0o600)

    def test_recover_creation_from_server_after_lost_checkpoint(self):
        self.loader.get = Mock(return_value=[{'name': 'demo unique', 'id': 'existing', 'areaId': 'area'}])
        self.loader.post = Mock()
        value = self.loader.named_resource('institution', '/nutrition/institutions', {'name': 'demo unique', 'areaId': 'area'})
        self.assertEqual(value, 'existing')
        self.loader.post.assert_not_called()

    def test_ambiguous_create_does_not_duplicate(self):
        self.loader.state['pending_facility'] = True
        self.loader.get = Mock(return_value=[])
        self.loader.post = Mock()
        with self.assertRaisesRegex(RuntimeError, 'unresolved'):
            self.loader.named_resource('facility', '/education/facilities', {'name': 'demo'})
        self.loader.post.assert_not_called()

    def test_wrong_area_cannot_be_reused(self):
        self.loader.get = Mock(return_value=[{'name': 'demo', 'id': 'old', 'areaId': 'wrong'}])
        with self.assertRaisesRegex(RuntimeError, 'another area'):
            self.loader.named_resource('facility', '/education/facilities', {'name': 'demo', 'areaId': 'correct'})

    def test_independent_review_and_demo_label_required(self):
        self.loader.subject, self.loader.review_subject = 'uploader', 'reviewer'
        review = {'reviewer': 'reviewer', 'disposition': 'DEFER', 'reason': 'SCRIPTED DEMONSTRATION REVIEW: uncertain'}
        self.loader.check_review(review, 'DEFER')
        for changed in ({'reviewer': 'uploader'}, {'reason': 'Unlabeled'}, {'disposition': 'CONFIRM'}):
            with self.assertRaises(RuntimeError):
                self.loader.check_review({**review, **changed}, 'DEFER')

    def test_database_reset_stops_before_mutation(self):
        state = {'run': 'test', 'app_url': 'http://localhost:5173', 'issuer': 'http://localhost:8180/realms/civiclens', 'area': 'stale'}
        self.loader.args.state.write_text(json.dumps(state))
        env = self.root / '.env'
        env.write_text('DEV_ANALYST_USERNAME=unit\nDEV_ANALYST_PASSWORD=unit\nDEV_VIEWER_USERNAME=unit-viewer\nDEV_VIEWER_PASSWORD=unit\n')
        args = argparse.Namespace(state=self.loader.args.state, env_file=env, app_url=state['app_url'], issuer=state['issuer'])
        with patch.object(demo.auth, 'token', return_value=('unit-token', {'civiclens_subject': 'unit'})), \
                patch.object(demo.Loader, 'get', return_value=[]), patch.object(demo.Loader, 'post') as post:
            with self.assertRaisesRegex(RuntimeError, 'database reset'):
                demo.Loader(args)
            post.assert_not_called()

    def test_cross_user_access_must_be_denied(self):
        self.loader.viewer = 'unit-only'
        with patch.object(demo.workflow, 'call') as call:
            self.loader.denied('/artifacts/unit/content')
            call.assert_called_once_with('unit-only', '/artifacts/unit/content', expected=404)


if __name__ == '__main__':
    unittest.main()
