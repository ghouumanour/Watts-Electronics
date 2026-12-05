from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)


@pytest.fixture(scope="session")
def test_env(tmp_path_factory: pytest.TempPathFactory):
    tmp_dir = tmp_path_factory.mktemp("watts_test_env")
    db_file = tmp_dir / "test_demo.db"
    model_dir = tmp_dir / "artifacts"
    reports_dir = tmp_dir / "reports"

    os.environ["APP_MODE"] = "demo"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-chars-long-watts-demo"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    os.environ["DATABASE_RO_URL"] = f"sqlite:///{db_file.as_posix()}?mode=ro"
    os.environ["ML_MODEL_DIR"] = str(model_dir)
    os.environ["REPORTS_DIR"] = str(reports_dir)
    os.environ["LLM_PROVIDER"] = "local_demo"
    os.environ["GEMINI_API_KEY"] = ""
    os.environ["DEMO_USER_PASSWORD"] = "TestDemoPass2026!"
    os.environ["DEMO_ADMIN_PASSWORD"] = "TestAdminPass2026!"

    from app.core.config import get_settings
    from app.db.session import get_session_factory, reset_engine_caches

    get_settings.cache_clear()
    reset_engine_caches()

    from demo.seed import seed_database
    from ai_engine.ml.pipeline import train_demo_model
    from ai_engine.rag.rag_service import RagService
    from app.services.alerts_service import refresh_smart_alerts

    seed_database(reset=True)
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        train_demo_model(db, model_dir=model_dir)
        RagService().index_demo_documents(db, force_reindex=True)
        refresh_smart_alerts(db)

    return {"db_file": db_file, "model_dir": model_dir, "reports_dir": reports_dir}


@pytest.fixture(scope="session")
def client(test_env):
    from app.main import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def viewer_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "professeur@watts-demo.local", "TestDemoPass2026!")


@pytest.fixture(scope="session")
def analyst_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "analyst@watts-demo.local", "TestDemoPass2026!")


@pytest.fixture(scope="session")
def admin_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "admin@watts-demo.local", "TestAdminPass2026!")
