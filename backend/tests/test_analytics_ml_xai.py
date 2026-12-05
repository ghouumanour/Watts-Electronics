from __future__ import annotations

from fastapi.testclient import TestClient


def test_kpis_and_filters_consistency(client: TestClient, viewer_headers: dict[str, str]):
    resp = client.get("/api/v1/analytics/kpis", headers=viewer_headers)
    assert resp.status_code == 200
    kpis = resp.json()
    assert kpis["total_inspections"] == 1200
    assert kpis["conforming_count"] + kpis["defective_count"] == kpis["total_inspections"]
    expected_rate = round(100.0 * kpis["defective_count"] / kpis["total_inspections"], 2)
    assert kpis["failure_rate_pct"] == expected_rate

    filtered = client.get("/api/v1/analytics/kpis?status=DEFAILLANT", headers=viewer_headers).json()
    assert filtered["conforming_count"] == 0
    assert filtered["defective_count"] == kpis["defective_count"]


def test_ml_prediction_and_shap_xai(client: TestClient, viewer_headers: dict[str, str]):
    metrics = client.get("/api/v1/ml/metrics", headers=viewer_headers)
    assert metrics.status_code == 200
    assert metrics.json()["roc_auc"] > 0.70
    assert metrics.json()["is_demo_model"] is True

    sample_features = {
        "temperature_c": 82.0,
        "vibration_mms": 5.1,
        "voltage_v": 238.0,
        "current_a": 11.2,
        "humidity_pct": 50.0,
        "cycle_time_sec": 55.0,
        "solder_quality_score": 61.0,
        "ambient_noise_db": 78.0,
        "operating_hours": 1800.0,
        "maintenance_age_days": 58,
        "category": "Power Modules",
        "line_code": "LINE-B",
    }
    pred = client.post("/api/v1/ml/predict", headers=viewer_headers, json={"features": sample_features})
    assert pred.status_code == 200
    p_data = pred.json()
    assert 0.0 <= p_data["failure_probability"] <= 1.0

    # Seuil très strict vs très lâche
    pred_low = client.post(
        "/api/v1/ml/predict",
        headers=viewer_headers,
        json={"features": sample_features, "threshold": 0.05},
    ).json()
    assert pred_low["predicted_defective"] is True

    # SHAP global & local
    g_shap = client.get("/api/v1/xai/global", headers=viewer_headers)
    assert g_shap.status_code == 200
    assert len(g_shap.json()["features"]) > 0

    l_shap = client.post(
        "/api/v1/xai/local",
        headers=viewer_headers,
        json={"features": sample_features},
    )
    assert l_shap.status_code == 200
    xai = l_shap.json()
    assert len(xai["contributions"]) == 12
    assert "causalité" in xai["causality_disclaimer"].lower()


def test_what_if_does_not_modify_database(client: TestClient, viewer_headers: dict[str, str]):
    before_kpis = client.get("/api/v1/analytics/kpis", headers=viewer_headers).json()
    sim = client.post(
        "/api/v1/what-if/simulate",
        headers=viewer_headers,
        json={"product_sku": "WE-DEMO-001", "percent_changes": {"temperature_c": 15.0}},
    )
    assert sim.status_code == 200, sim.text
    body = sim.json()
    assert body["database_modified"] is False
    assert "before" in body and "after" in body

    after_kpis = client.get("/api/v1/analytics/kpis", headers=viewer_headers).json()
    assert after_kpis == before_kpis
