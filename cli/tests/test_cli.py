"""Unit tests for the CloudPilot CLI."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from cli.config import load_config, save_config
from cli.main import main


class TestCloudPilotCLI(unittest.TestCase):
    """Test suite for cloudpilot CLI commands."""

    def test_init_creates_config_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            with (
                patch("cli.main.Path.cwd", return_value=tmp_path),
                patch("cli.config.Path.cwd", return_value=tmp_path),
            ):
                    rc = main(["init", "--name", "demo-api", "--host", "1.2.3.4"])
                    self.assertEqual(rc, 0)
                    cfg_file = tmp_path / "cloudpilot.json"
                    self.assertTrue(cfg_file.exists())
                    data = json.loads(cfg_file.read_text(encoding="utf-8"))
                    self.assertEqual(data["app_name"], "demo-api")
                    self.assertEqual(data["ec2_host"], "1.2.3.4")

                    # Without --force, second init should return 1
                    rc_dup = main(["init", "--name", "other"])
                    self.assertEqual(rc_dup, 1)

    def test_status_returns_zero_when_all_endpoints_ok(self):
        with patch("cli.main._http_get_json", return_value=(200, {"status": "ok"})):
            rc = main(["status", "--host", "52.202.220.47", "--port", "8000"])
            self.assertEqual(rc, 0)

    def test_status_returns_nonzero_on_failure(self):
        with patch("cli.main._http_get_json", side_effect=TimeoutError("timed out")):
            rc = main(["status", "--host", "127.0.0.1", "--port", "8000"])
            self.assertEqual(rc, 1)

    def test_deploy_invokes_ssh_with_deploy_script(self):
        mock_proc = MagicMock(returncode=0)
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "cloudpilot.json"
            save_config(
                {
                    "app_name": "demo",
                    "image": "ghcr.io/org/demo",
                    "port": 8000,
                    "ec2_host": "52.202.220.47",
                    "ec2_user": "ubuntu",
                    "ssh_key_path": "~/.ssh/id_rsa",
                    "remote_dir": "/opt/cloudpilot",
                },
                cfg_path,
            )
            loaded = load_config(cfg_path)
            with (
                patch("cli.main.load_config", return_value=loaded),
                patch("cli.main.subprocess.run", return_value=mock_proc) as run_mock,
            ):
                    rc = main(["deploy", "--tag", "v1.2.3"])
                    self.assertEqual(rc, 0)
                    called_cmd = run_mock.call_args[0][0]
                    self.assertEqual(called_cmd[0], "ssh")
                    self.assertIn("ubuntu@52.202.220.47", called_cmd)
                    self.assertIn("/opt/cloudpilot/scripts/deploy.sh v1.2.3", called_cmd[-1])

    def test_rollback_invokes_ssh_with_rollback_script(self):
        mock_proc = MagicMock(returncode=0)
        with patch("cli.main.subprocess.run", return_value=mock_proc) as run_mock:
            rc = main(["rollback", "--tag", "v1.0.0"])
            self.assertEqual(rc, 0)
            called_cmd = run_mock.call_args[0][0]
            self.assertIn("/opt/cloudpilot/scripts/rollback.sh v1.0.0", called_cmd[-1])


if __name__ == "__main__":
    unittest.main()
