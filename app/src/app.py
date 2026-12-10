"""CloudPilot Sample Microservice.

Exposes application info, health/readiness probes, and Prometheus metrics
for automated deployment verification and infrastructure monitoring.
"""

import os
import time
from datetime import UTC, datetime

from flask import Flask, Response, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

START_TIME = time.time()

REQUEST_COUNT = Counter(
    "cloudpilot_http_requests_total",
    "Total HTTP requests processed",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "cloudpilot_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

APP_READY = Gauge(
    "cloudpilot_app_ready",
    "Application readiness status (1 = ready, 0 = not ready)",
)


def create_app(test_config=None):
    """Application factory for CloudPilot service."""
    app = Flask(__name__)
    app.config.update(
        APP_NAME="cloudpilot-api",
        APP_VERSION=os.getenv("APP_VERSION", "1.0.0"),
        GIT_SHA=os.getenv("GIT_SHA", "local"),
        ENVIRONMENT=os.getenv("ENVIRONMENT", "development"),
        READY=True,
    )
    if test_config:
        app.config.update(test_config)

    APP_READY.set(1 if app.config["READY"] else 0)

    @app.before_request
    def _start_timer():
        request._start_time = time.perf_counter()

    @app.after_request
    def _record_metrics(response):
        endpoint = request.path
        if endpoint != "/metrics":
            duration = time.perf_counter() - getattr(request, "_start_time", time.perf_counter())
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=endpoint,
                status=response.status_code,
            ).inc()
            REQUEST_LATENCY.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(duration)
        return response

    @app.get("/")
    def index():
        return jsonify(
            {
                "service": app.config["APP_NAME"],
                "version": app.config["APP_VERSION"],
                "environment": app.config["ENVIRONMENT"],
                "status": "running",
                "timestamp": datetime.now(UTC).isoformat(),
            }
        ), 200

    @app.get("/health")
    def health():
        """Liveness probe endpoint."""
        uptime_seconds = round(time.time() - START_TIME, 2)
        return jsonify(
            {
                "status": "healthy",
                "uptime_seconds": uptime_seconds,
                "version": app.config["APP_VERSION"],
            }
        ), 200

    @app.get("/ready")
    def ready():
        """Readiness probe endpoint used by deploy & rollback verification."""
        if not app.config["READY"]:
            APP_READY.set(0)
            return jsonify({"status": "not_ready"}), 503
        APP_READY.set(1)
        return jsonify(
            {
                "status": "ready",
                "version": app.config["APP_VERSION"],
                "git_sha": app.config["GIT_SHA"],
            }
        ), 200

    @app.get("/api/info")
    def info():
        """Deployment metadata endpoint."""
        return jsonify(
            {
                "service": app.config["APP_NAME"],
                "version": app.config["APP_VERSION"],
                "git_sha": app.config["GIT_SHA"],
                "environment": app.config["ENVIRONMENT"],
                "uptime_seconds": round(time.time() - START_TIME, 2),
            }
        ), 200

    @app.get("/metrics")
    def metrics():
        """Prometheus scrape endpoint."""
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
