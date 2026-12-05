from __future__ import annotations

from fastapi.testclient import TestClient


def test_rag_grounded_and_unknown_handling(client: TestClient, viewer_headers: dict[str, str]):
    ok = client.post(
        "/api/v1/rag/search",
        headers=viewer_headers,
        json={"question": "Quelle est la procédure qualité pour la surveillance thermique et les vibrations ?"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["found"] is True
    assert len(body["sources"]) >= 1

    unknown = client.post(
        "/api/v1/rag/search",
        headers=viewer_headers,
        json={"question": "zxqvbnm qwertyuiop astrophotographie quantique"},
    )
    assert unknown.status_code == 200
    assert unknown.json()["found"] is False


def test_orchestrator_intents_and_context_followup(client: TestClient, viewer_headers: dict[str, str]):
    # 1. Statistiques
    r1 = client.post(
        "/api/v1/chat/ask",
        headers=viewer_headers,
        json={"question": "Combien de produits ont été analysés ?"},
    ).json()
    assert r1["intent"] == "STATISTICS"
    assert "1200" in r1["answer"]
    sid = r1["session_uuid"]

    # 2. Prédiction suivie d'explication SHAP avec contexte conversationnel
    r2 = client.post(
        "/api/v1/chat/ask",
        headers=viewer_headers,
        json={"question": "Fais une prédiction ML pour WE-DEMO-003", "session_uuid": sid},
    ).json()
    assert r2["intent"] == "PREDICTION"
    assert "WE-DEMO-003" in r2["answer"]

    r3 = client.post(
        "/api/v1/chat/ask",
        headers=viewer_headers,
        json={"question": "Pourquoi ce produit est-il considéré comme risqué ?", "session_uuid": sid},
    ).json()
    assert r3["intent"] == "EXPLANATION"
    assert "WE-DEMO-003" in r3["answer"]

    # 3. Dashboard Copilot allowlist
    r4 = client.post(
        "/api/v1/chat/ask",
        headers=viewer_headers,
        json={"question": "Affiche uniquement les produits défaillants", "session_uuid": sid},
    ).json()
    assert r4["intent"] == "DASHBOARD_ACTION"
    assert r4["copilot_actions"][0]["action"] == "FILTER_STATUS"

    # 4. Out of scope
    r5 = client.post(
        "/api/v1/chat/ask",
        headers=viewer_headers,
        json={"question": "Quelle est la météo à Paris ?", "session_uuid": sid},
    ).json()
    assert r5["intent"] == "OUT_OF_SCOPE"


def test_pdf_report_generation_and_real_evaluation(client: TestClient, viewer_headers: dict[str, str]):
    rep = client.post(
        "/api/v1/reports/generate",
        headers=viewer_headers,
        json={"title": "Rapport Test Pytest Demo"},
    )
    assert rep.status_code == 200, rep.text
    meta = rep.json()
    assert meta["size_bytes"] > 1000

    dl = client.get(meta["download_url"], headers=viewer_headers)
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF-")

    ev = client.post(
        "/api/v1/evaluation/run",
        headers=viewer_headers,
        json={"run_name": "Pytest Real Benchmark"},
    )
    assert ev.status_code == 200, ev.text
    metrics = ev.json()
    assert metrics["total_questions"] >= 15
    assert metrics["intent_accuracy"] >= 0.90
    assert metrics["sql_execution_accuracy"] == 1.0
    assert metrics["out_of_scope_accuracy"] == 1.0
    assert metrics["avg_response_time_ms"] > 0.0
