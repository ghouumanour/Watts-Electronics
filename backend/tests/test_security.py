from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging_config import SecretRedactionFilter
from app.core.security_guard import SecurityViolationError, validate_fail_closed


def test_fail_closed_rejects_prod_patterns():
    bad_db = Settings(
        APP_MODE="demo",
        JWT_SECRET_KEY="a" * 40,
        DATABASE_URL="postgresql+psycopg://user:pass@watts-prod.internal:5432/db",
        DATABASE_RO_URL="postgresql+psycopg://ro:pass@localhost:5432/demo",
    )
    with pytest.raises(SecurityViolationError):
        validate_fail_closed(bad_db)

    bad_ro = Settings(
        APP_MODE="demo",
        JWT_SECRET_KEY="a" * 40,
        DATABASE_URL="postgresql+psycopg://same_user:pass@localhost:5432/watts_demo",
        DATABASE_RO_URL="postgresql+psycopg://same_user:pass@localhost:5432/watts_demo",
    )
    with pytest.raises(SecurityViolationError):
        validate_fail_closed(bad_ro)

    bad_secret = Settings(
        APP_MODE="demo",
        JWT_SECRET_KEY="CHANGE_ME_PLACEHOLDER",
        DATABASE_URL="sqlite:///./demo.db",
        DATABASE_RO_URL="sqlite:///file:demo.db?mode=ro",
    )
    with pytest.raises(SecurityViolationError):
        validate_fail_closed(bad_secret)


def test_auth_and_rbac_enforcement(
    client: TestClient,
    viewer_headers: dict[str, str],
    analyst_headers: dict[str, str],
    admin_headers: dict[str, str],
):
    # Sans jeton -> 401
    assert client.get("/api/v1/analytics/kpis").status_code == 401

    # Demo viewer ne peut pas réindexer RAG (admin requis -> 403)
    assert client.post("/api/v1/rag/reindex", headers=viewer_headers).status_code == 403
    assert client.post("/api/v1/rag/reindex", headers=analyst_headers).status_code == 403
    assert client.post("/api/v1/rag/reindex", headers=admin_headers).status_code == 200

    # Alertes : viewer ne peut pas acquitter, analyst le peut
    alerts = client.get("/api/v1/alerts", headers=viewer_headers).json()
    assert len(alerts) > 0
    alert_id = alerts[0]["id"]
    assert client.post(f"/api/v1/alerts/{alert_id}/ack", headers=viewer_headers).status_code == 403
    assert client.post(f"/api/v1/alerts/{alert_id}/ack", headers=analyst_headers).status_code == 200


def test_secret_redaction_filter():
    flt = SecretRedactionFilter()
    rec = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=1,
        msg="Authorization Bearer eyJhbGciOiJIUzI1NiJ9.abc password=SuperSecret123 postgresql+psycopg://admin:MyDbPass@host/db",
        args=(),
        exc_info=None,
    )
    flt.filter(rec)
    assert "SuperSecret123" not in rec.msg
    assert "MyDbPass" not in rec.msg
    assert "eyJhbGciOiJIUzI1NiJ9" not in rec.msg
    assert "[REDACTED]" in rec.msg


def test_report_download_blocks_path_traversal(client: TestClient, viewer_headers: dict[str, str]):
    resp = client.get("/api/v1/reports/download/..%2F..%2F.env", headers=viewer_headers)
    assert resp.status_code in (400, 404)
