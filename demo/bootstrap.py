from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ai_engine.ml.pipeline import train_demo_model
from ai_engine.rag.rag_service import RagService
from app.db.session import get_session_factory
from app.services.alerts_service import refresh_smart_alerts
from demo.seed import seed_database


def bootstrap_all(reset: bool = False) -> dict:
    """
    Idempotent full Demo bootstrap:
    1. Seed synthetic database (lines, products, batches, inspections, demo users)
    2. Train Demo XGBoost pipeline & score ml_predictions
    3. Index sanitized RAG documents in demo/docs_rag/
    4. Compute initial Smart Alerts
    """
    seed_counts = seed_database(reset=reset)
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        ml_metrics = train_demo_model(db)
        rag_stats = RagService().index_demo_documents(db, force_reindex=reset)
        alerts = refresh_smart_alerts(db)
    return {
        "seed": seed_counts,
        "ml_roc_auc": ml_metrics["roc_auc"],
        "ml_f1": ml_metrics["f1_score"],
        "rag": rag_stats,
        "alerts_count": len(alerts),
    }


if __name__ == "__main__":
    res = bootstrap_all(reset="--reset" in sys.argv)
    print(f"[BOOTSTRAP OK] {res}")
