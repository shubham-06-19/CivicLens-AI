import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('release_configure',Path(__file__).with_name('configure.py'))
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ConfigureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.env=self.root/'.env'
        self.envpatch=patch.dict(os.environ,{'CIVICLENS_APP_PORT':'15174','CIVICLENS_OIDC_PORT':'18181'},clear=False)
        self.envpatch.start(); self.addCleanup(self.envpatch.stop)

    @patch.object(module.subprocess,'check_output',return_value='')
    @patch.object(module.socket,'socket')
    def test_setup_preserves_credentials_and_is_repeatable(self,socket,command):
        self.env.write_text('DATABASE_PASSWORD=owner-existing-value\nMAPILLARY_ACCESS_TOKEN=owner-provider-value\n')
        module.configure(self.root,self.env)
        before=self.env.read_bytes()
        module.configure(self.root,self.env)
        self.assertEqual(before,self.env.read_bytes())
        self.assertIn(b'MAPILLARY_ACCESS_TOKEN=owner-provider-value',before)
        self.assertEqual(self.env.stat().st_mode & 0o777,0o600)
        self.assertTrue((self.root/'experiments/vision/output/roads').is_dir())

    @patch.object(module.subprocess,'check_output',return_value='')
    @patch.object(module.socket,'socket')
    def test_placeholder_replaced_once(self,socket,command):
        self.env.write_text('DATABASE_PASSWORD=generated-by-bootstrap\n')
        module.configure(self.root,self.env)
        self.assertEqual(self.env.read_text().count('DATABASE_PASSWORD='),1)
        self.assertNotIn('generated-by-bootstrap',self.env.read_text())

    def test_invalid_or_duplicate_ports_rejected(self):
        with patch.dict(os.environ,{'CIVICLENS_APP_PORT':'18181'}):
            with self.assertRaisesRegex(ValueError,'different'):
                module.configure(self.root,self.env)

    @patch.object(module.subprocess,'check_output',return_value='')
    @patch.object(module.socket,'socket')
    def test_duplicate_environment_key_rejected(self,socket,command):
        self.env.write_text('X=one\nX=two\n')
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            module.configure(self.root,self.env)
        self.assertEqual(self.env.read_text(),'X=one\nX=two\n')

    @patch.object(module.subprocess,'check_output',return_value='')
    @patch.object(module.socket,'socket')
    def test_other_project_busy_port_rejected(self,socket,command):
        socket.return_value.__enter__.return_value.bind.side_effect=OSError('busy')
        with self.assertRaisesRegex(ValueError,'outside'):
            module.configure(self.root,self.env)
        self.assertFalse(self.env.exists())

    @patch.object(module.subprocess,'check_output',side_effect=['own-container','8080/tcp -> 127.0.0.1:18181\n5173/tcp -> 127.0.0.1:15174\n'])
    @patch.object(module.socket,'socket')
    def test_existing_project_ports_allowed(self,socket,command):
        socket.return_value.__enter__.return_value.bind.side_effect=OSError('busy')
        module.configure(self.root,self.env)
        self.assertTrue(self.env.exists())
