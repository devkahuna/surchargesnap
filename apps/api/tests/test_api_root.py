"""The bare host must not answer with raw JSON: browsers pretty-print it, which made the
deployed API look like a broken frontend. `/` redirects to the docs; the service description
moved to `/info`.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_redirects_to_docs():
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_root_serves_docs_when_followed():
    response = client.get("/")  # follows the redirect
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "swagger" in response.text.lower()


def test_info_keeps_the_service_description():
    body = client.get("/info").json()
    assert body["service"] == "SurchargeSnap Forensic API"
    assert body["version"] == "0.1.0"
    assert body["docs_url"] == "/docs"
    assert body["health_url"] == "/api/v1/health"


def test_health_is_unchanged():
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok"
