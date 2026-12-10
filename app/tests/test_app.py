"""Unit tests for the CloudPilot sample microservice."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.app import create_app


def test_index_returns_service_metadata():
    app = create_app({"APP_VERSION": "2.1.0", "ENVIRONMENT": "staging"})
    client = app.test_client()

    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["service"] == "cloudpilot-api"
    assert data["version"] == "2.1.0"
    assert data["environment"] == "staging"
    assert data["status"] == "running"


def test_health_endpoint():
    app = create_app()
    client = app.test_client()

    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "healthy"
    assert "uptime_seconds" in data


def test_ready_endpoint_when_ready():
    app = create_app({"READY": True, "GIT_SHA": "abc1234"})
    client = app.test_client()

    resp = client.get("/ready")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ready"
    assert data["git_sha"] == "abc1234"


def test_ready_endpoint_when_not_ready():
    app = create_app({"READY": False})
    client = app.test_client()

    resp = client.get("/ready")
    assert resp.status_code == 503
    assert resp.get_json()["status"] == "not_ready"


def test_api_info_endpoint():
    app = create_app({"APP_VERSION": "1.2.3", "GIT_SHA": "deadbeef"})
    client = app.test_client()

    resp = client.get("/api/info")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["version"] == "1.2.3"
    assert data["git_sha"] == "deadbeef"


def test_metrics_endpoint_exposes_prometheus_metrics():
    app = create_app()
    client = app.test_client()

    client.get("/health")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.data.decode("utf-8")
    assert "cloudpilot_http_requests_total" in body
    assert "cloudpilot_http_request_duration_seconds" in body
    assert "cloudpilot_app_ready" in body
