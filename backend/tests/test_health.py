"""Santé du service, documentation OpenAPI et CORS."""

from __future__ import annotations

CONTRACT_PATHS = [
    "/api/health",
    "/api/meetings",
    "/api/meetings/{meeting_id}",
    "/api/meetings/{meeting_id}/extract",
    "/api/meetings/{meeting_id}/actions",
    "/api/proposals/{proposal_id}",
    "/api/proposals/{proposal_id}/approve",
    "/api/proposals/{proposal_id}/reject",
    "/api/actions/{action_id}/status",
    "/api/actions/{action_id}/submit",
    "/api/actions/{action_id}/review",
    "/api/actions/{action_id}/history",
    "/api/dashboard",
]


def test_health_returns_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_documentation_is_generated(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200

    spec = client.get("/openapi.json").json()
    assert spec["info"]["title"].startswith("MEETING2ACTION")
    for path in CONTRACT_PATHS:
        assert path in spec["paths"], f"route manquante dans OpenAPI : {path}"


def test_cors_allows_configured_frontend_origin(client):
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_unknown_route_returns_detail_json(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert "detail" in response.json()
