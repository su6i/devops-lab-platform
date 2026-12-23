"""Demo HTTP service exposing status, health, and Prometheus metrics endpoints."""

from __future__ import annotations

import os
import time
from typing import Any

from flask import Flask, Response, g, jsonify, render_template, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)


def create_app(config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    app.config.update(
        APP_NAME=os.getenv("APP_NAME", "cv"),
        APP_VERSION=os.getenv("APP_VERSION", "0.1.0"),
        APP_COMMIT_SHA=os.getenv("APP_COMMIT_SHA", "dev"),
        APP_ENV=os.getenv("APP_ENV", "dev"),
    )
    if config:
        app.config.update(config)

    registry = CollectorRegistry()
    request_count = Counter(
        "http_requests_total",
        "Total HTTP requests handled by the service.",
        ["method", "endpoint", "status"],
        registry=registry,
    )
    request_duration = Histogram(
        "http_request_duration_seconds",
        "HTTP request latency in seconds.",
        ["method", "endpoint"],
        registry=registry,
    )

    @app.before_request
    def _start_timer() -> None:
        g.request_start_time = time.perf_counter()

    @app.after_request
    def _record_metrics(response: Response) -> Response:
        endpoint = request.url_rule.rule if request.url_rule else "unknown"
        start_time = getattr(g, "request_start_time", None)
        if start_time is not None:
            request_duration.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(time.perf_counter() - start_time)
        request_count.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()
        return response

    @app.get("/")
    def index() -> tuple[Response | str, int]:
        payload = {
            "app": app.config["APP_NAME"],
            "version": app.config["APP_VERSION"],
            "commit_sha": app.config["APP_COMMIT_SHA"],
            "environment": app.config["APP_ENV"],
        }
        best = request.accept_mimetypes.best_match(["application/json", "text/html"])
        if (
            best == "text/html"
            and request.accept_mimetypes["text/html"]
            > request.accept_mimetypes["application/json"]
        ):
            return (
                render_template(
                    "index.html",
                    app_name=payload["app"],
                    version=payload["version"],
                    commit_sha=payload["commit_sha"],
                    environment=payload["environment"],
                ),
                200,
            )
        return jsonify(payload), 200

    @app.get("/health")
    def health() -> tuple[Response, int]:
        return jsonify({"status": "ok"}), 200

    @app.get("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(registry), mimetype=CONTENT_TYPE_LATEST)

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")  # noqa: S104
    port = int(os.getenv("APP_PORT", "8000"))
    app.run(host=host, port=port)
