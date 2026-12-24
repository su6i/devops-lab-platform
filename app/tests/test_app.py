"""Unit tests for the demo-app HTTP endpoints."""

from __future__ import annotations

import pytest

from main import create_app


@pytest.fixture
def client():
    app = create_app(
        {
            "TESTING": True,
            "APP_NAME": "demo-app",
            "APP_VERSION": "1.2.3",
            "APP_COMMIT_SHA": "abc123def456",
            "APP_ENV": "test",
        }
    )
    return app.test_client()


def test_index_returns_service_metadata(client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.get_json() == {
        "app": "demo-app",
        "version": "1.2.3",
        "commit_sha": "abc123def456",
        "environment": "test",
    }


def test_index_reads_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "custom-demo")
    monkeypatch.setenv("APP_VERSION", "2.0.0")
    monkeypatch.setenv("APP_COMMIT_SHA", "deadbeef")
    monkeypatch.setenv("APP_ENV", "staging")

    app = create_app({"TESTING": True})
    response = app.test_client().get("/")

    assert response.status_code == 200
    assert response.get_json() == {
        "app": "custom-demo",
        "version": "2.0.0",
        "commit_sha": "deadbeef",
        "environment": "staging",
    }


def test_health_returns_ok(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_metrics_returns_prometheus_format(client) -> None:
    client.get("/")
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    body = response.get_data(as_text=True)
    assert "http_requests_total" in body
    assert 'endpoint="/"' in body
    assert 'endpoint="/health"' in body
    assert "http_request_duration_seconds" in body


def test_index_returns_html_for_browser_requests(client) -> None:
    response = client.get("/", headers={"Accept": "text/html"})

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    body = response.get_data(as_text=True)
    assert "demo-app" in body
    assert "1.2.3" in body
    assert "abc123def456" in body
    assert "test" in body
    assert "Amir Shirali Pour" in body
    assert "Nedder Belbia" in body
    assert "/static/avatars/amir.jpg" in body
    assert "/static/avatars/lakhdar.jpg" in body


def test_avatar_assets_are_served(client) -> None:
    for path in ("/static/avatars/amir.jpg", "/static/avatars/lakhdar.jpg"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.mimetype == "image/jpeg"
        assert len(response.data) > 1000
