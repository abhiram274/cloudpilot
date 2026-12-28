"""CloudPilot CLI entry point."""

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path

from cli import __version__
from cli.config import DEFAULT_CONFIG_NAME, default_config, load_config, save_config

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run(cmd: list[str], cwd: Path | None = None) -> int:
    """Execute a subprocess command and stream output."""
    print(f"[cloudpilot] $ {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False, cwd=cwd)
    return result.returncode


def _http_get_json(url: str, timeout: int = 5) -> tuple[int, dict]:
    """Perform an HTTP GET request and parse JSON response."""
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
        return resp.status, json.loads(body)


def _ssh_cmd(cfg: dict, remote_cmd: str) -> list[str]:
    """Build an SSH command targeting the configured EC2 host."""
    key_path = str(Path(cfg["ssh_key_path"]).expanduser())
    target = f"{cfg['ec2_user']}@{cfg['ec2_host']}"
    return [
        "ssh",
        "-i",
        key_path,
        "-o",
        "StrictHostKeyChecking=accept-new",
        target,
        remote_cmd,
    ]


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize a cloudpilot.json file in the current directory."""
    target = Path.cwd() / DEFAULT_CONFIG_NAME
    if target.exists() and not args.force:
        print(f"[cloudpilot] {target} already exists. Use --force to overwrite.")
        return 1
    cfg = default_config(app_name=args.name, host=args.host)
    if args.image:
        cfg["image"] = args.image
    save_config(cfg, target)
    print(f"[cloudpilot] Created {target}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Check live health, readiness, and app metadata."""
    cfg = load_config()
    host = args.host or cfg["ec2_host"]
    port = args.port or cfg["port"]
    base_url = f"http://{host}:{port}"

    endpoints = [
        ("health", cfg.get("health_path", "/health")),
        ("ready", cfg.get("ready_path", "/ready")),
        ("info", "/api/info"),
    ]
    all_ok = True
    for label, path in endpoints:
        url = f"{base_url}{path}"
        try:
            status_code, payload = _http_get_json(url)
            print(f"[OK] {label:6s} ({status_code}) -> {json.dumps(payload)}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[FAIL] {label:6s} ({url}) -> {exc}")
            all_ok = False
    return 0 if all_ok else 1


def cmd_provision(args: argparse.Namespace) -> int:
    """Provision or destroy AWS Free Tier infrastructure via Terraform."""
    tf_dir = REPO_ROOT / "terraform"
    if _run(["terraform", "init"], cwd=tf_dir) != 0:
        return 1
    if args.destroy:
        return _run(["terraform", "destroy", "-auto-approve"], cwd=tf_dir)
    if args.apply:
        return _run(["terraform", "apply", "-auto-approve"], cwd=tf_dir)
    return _run(["terraform", "plan"], cwd=tf_dir)


def cmd_bootstrap(args: argparse.Namespace) -> int:
    """Configure an EC2 host using Ansible."""
    ansible_dir = REPO_ROOT / "ansible"
    cmd = ["ansible-playbook", "playbooks/site.yml"]
    if args.tag:
        cmd.extend(["-e", f"cloudpilot_app_tag={args.tag}"])
    return _run(cmd, cwd=ansible_dir)


def cmd_deploy(args: argparse.Namespace) -> int:
    """Deploy a container tag to EC2 with health checks and auto-rollback."""
    cfg = load_config()
    tag = args.tag or "latest"
    remote_dir = cfg["remote_dir"]
    image = args.image or cfg["image"]

    if args.local:
        return _run(
            ["bash", f"{REPO_ROOT}/scripts/deploy.sh", tag],
            cwd=REPO_ROOT,
        )

    remote_cmd = (
        f"CLOUDPILOT_DIR={remote_dir} APP_IMAGE={image} "
        f"{remote_dir}/scripts/deploy.sh {tag}"
    )
    return _run(_ssh_cmd(cfg, remote_cmd))


def cmd_rollback(args: argparse.Namespace) -> int:
    """Roll back EC2 deployment to the previous healthy tag."""
    cfg = load_config()
    remote_dir = cfg["remote_dir"]
    image = cfg["image"]
    tag = args.tag or ""
    remote_cmd = (
        f"CLOUDPILOT_DIR={remote_dir} APP_IMAGE={image} "
        f"{remote_dir}/scripts/rollback.sh {tag}"
    ).strip()
    return _run(_ssh_cmd(cfg, remote_cmd))


def cmd_logs(args: argparse.Namespace) -> int:
    """Tail container logs from the EC2 host."""
    cfg = load_config()
    remote_dir = cfg["remote_dir"]
    remote_cmd = (
        f"cd {remote_dir} && docker compose logs --tail={args.tail} {args.service}"
    )
    return _run(_ssh_cmd(cfg, remote_cmd))


def build_parser() -> argparse.ArgumentParser:
    """Construct the CloudPilot CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="cloudpilot",
        description="CloudPilot CLI — provision, deploy, monitor, and roll back containerized apps on AWS.",
    )
    parser.add_argument("--version", action="version", version=f"cloudpilot {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a cloudpilot.json config file")
    p_init.add_argument("--name", default="my-app", help="Application name")
    p_init.add_argument("--host", default="127.0.0.1", help="EC2 host or IP")
    p_init.add_argument("--image", default="", help="Container image repository")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing config")
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Check live /health, /ready, and /api/info")
    p_status.add_argument("--host", help="Target host/IP (overrides cloudpilot.json)")
    p_status.add_argument("--port", type=int, help="Target port (overrides cloudpilot.json)")
    p_status.set_defaults(func=cmd_status)

    p_prov = sub.add_parser("provision", help="Run Terraform plan/apply/destroy")
    p_prov.add_argument("--apply", action="store_true", help="Apply Terraform changes")
    p_prov.add_argument("--destroy", action="store_true", help="Destroy Terraform resources")
    p_prov.set_defaults(func=cmd_provision)

    p_boot = sub.add_parser("bootstrap", help="Run Ansible site.yml on EC2")
    p_boot.add_argument("--tag", help="Initial image tag to deploy")
    p_boot.set_defaults(func=cmd_bootstrap)

    p_deploy = sub.add_parser("deploy", help="Deploy image tag with health check & auto-rollback")
    p_deploy.add_argument("--tag", default="latest", help="Image tag to deploy")
    p_deploy.add_argument("--image", help="Override container image")
    p_deploy.add_argument("--local", action="store_true", help="Run deploy.sh locally")
    p_deploy.set_defaults(func=cmd_deploy)

    p_rb = sub.add_parser("rollback", help="Roll back to previous healthy image tag")
    p_rb.add_argument("--tag", help="Specific tag to roll back to (default: last healthy)")
    p_rb.set_defaults(func=cmd_rollback)

    p_logs = sub.add_parser("logs", help="View container logs on EC2")
    p_logs.add_argument("--service", default="cloudpilot-app", help="Compose service name")
    p_logs.add_argument("--tail", type=int, default=50, help="Number of lines to show")
    p_logs.set_defaults(func=cmd_logs)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
