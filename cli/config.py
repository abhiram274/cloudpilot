"""Configuration management for the CloudPilot CLI."""

import json
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_NAME = "cloudpilot.json"


def default_config(app_name: str = "my-app", host: str = "127.0.0.1") -> dict[str, Any]:
    """Return a starter CloudPilot configuration dictionary."""
    return {
        "app_name": app_name,
        "image": "ghcr.io/abhiram274/cloudpilot",
        "port": 8000,
        "health_path": "/health",
        "ready_path": "/ready",
        "aws_region": "us-east-1",
        "ec2_host": host,
        "ec2_user": "ubuntu",
        "ssh_key_path": "~/.ssh/cloudpilot_ec2",
        "remote_dir": "/opt/cloudpilot",
    }


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load configuration from cloudpilot.json, falling back to defaults."""
    target = path or Path.cwd() / DEFAULT_CONFIG_NAME
    if not target.exists():
        return default_config()
    return json.loads(target.read_text(encoding="utf-8"))


def save_config(config: dict[str, Any], path: Path | None = None) -> Path:
    """Persist configuration to cloudpilot.json."""
    target = path or Path.cwd() / DEFAULT_CONFIG_NAME
    target.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return target
