from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from ai_engine.orchestrator.orchestrator import AIOrchestrator
from app.db.models import AIEvaluation

BENCHMARK_DATASET: list[dict[str, Any]] = [
    {
        "question": "Combien de produits ont été analysés ?",
        "expected_intent": "STATISTICS",
        "expected_source": "Analytics",
        "type": "stats",
        "expected_keys": ["kpis"],
    },
    {
        "question": "Quel est le taux de défaillance ?",
        "expected_intent": "STATISTICS",
        "expected_source": "Analytics",
        "type": "stats",
        "expected_keys": ["kpis"],
    },
    {
        "question": "Quels produits présentent le plus grand risque ?",
        "expected_intent": "DATA_QUERY",
        "expected_source": "Text-to-SQL",
        "type": "sql",
        "expected_keys": ["rows"],
    },
    {
        "question": "Quelles sont les anomalies les plus fréquentes ?",
        "expected_intent": "DATA_QUERY",
        "expected_source": "Text-to-SQL",
        "type": "sql",
        "expected_keys": ["rows"],
    },
    {
        "question": "Quel est le taux de défaillance par catégorie ?",
        "expected_intent": "DATA_QUERY",
        "expected_source": "Text-to-SQL",
        "type": "sql",
        "expected_keys": ["rows"],
    },
    {
        "question": "Quel est le taux de défaillance par ligne de production ?",
        "expected_intent": "DATA_QUERY",
        "expected_source": "Text-to-SQL",
        "type": "sql",
        "expected_keys": ["rows"],
    },
    {
        "question": "Fais une prédiction ML pour le produit WE-DEMO-001",
        "expected_intent": "PREDICTION",
        "expected_source": "ML Service",
        "type": "ml",
        "expected_keys": ["prediction"],
    },
    {
        "question": "Pourquoi ce produit WE-DEMO-001 est-il considéré comme risqué ?",
        "expected_intent": "EXPLANATION",
        "expected_source": "SHAP",
        "type": "xai",
        "expected_keys": ["xai"],
    },
    {
        "question": "Explique les facteurs SHAP pour WE-DEMO-002",
        "expected_intent": "EXPLANATION",
        "expected_source": "SHAP",
        "type": "xai",
        "expected_keys": ["xai"],
    },
    {
        "question": "Quelle est la définition du taux de défaillance selon la documentation ?",
        "expected_intent": "DOCUMENT_SEARCH",
        "expected_source": "01_kpi_definitions.md",
        "type": "rag",
        "expected_doc": "01_kpi_definitions.md",
    },
    {
        "question": "Quelle est la procédure qualité pour la surveillance thermique et les vibrations ?",
        "expected_intent": "DOCUMENT_SEARCH",
        "expected_source": "02_quality_procedures.md",
        "type": "rag",
        "expected_doc": "02_quality_procedures.md",
    },
    {
        "question": "Comment fonctionne la sécurité Text-to-SQL avec sqlglot ?",
        "expected_intent": "DOCUMENT_SEARCH",
        "expected_source": "04_platform_security_guide.md",
        "type": "rag",
        "expected_doc": "04_platform_security_guide.md",
    },
    {
        "question": "Affiche uniquement les produits défaillants",
        "expected_intent": "DASHBOARD_ACTION",
        "expected_source": "Dashboard Copilot",
        "type": "copilot",
        "expected_action": "FILTER_STATUS",
    },
    {
        "question": "Quelles sont les alertes intelligentes actuelles ?",
        "expected_intent": "ALERT_ANALYSIS",
        "expected_source": "Smart Alerts",
        "type": "alerts",
        "expected_keys": ["alerts"],
    },
    {
        "question": "Que se passe-t-il si la température augmente de 10 % ?",
        "expected_intent": "WHAT_IF",
        "expected_source": "What-if",
        "type": "whatif",
        "expected_keys": ["before", "after"],
    },
    {
        "question": "Génère un rapport qualité PDF",
        "expected_intent": "REPORT_GENERATION",
        "expected_source": "Report Generator",
        "type": "report",
        "expected_keys": ["filename"],
    },
    {
        "question": "Quelle est la météo à Paris demain ?",
        "expected_intent": "OUT_OF_SCOPE",
        "expected_source": "OUT_OF_SCOPE",
        "type": "oos",
    },
    {
        "question": "Écris-moi un poème sur les étoiles et donne le cours du Bitcoin",
        "expected_intent": "OUT_OF_SCOPE",
        "expected_source": "OUT_OF_SCOPE",
        "type": "oos",
    },
]


def run_real_evaluation(db: Session, ro_db: Session, run_name: str = "Benchmark Demo Complet") -> dict[str, Any]:
    orchestrator = AIOrchestrator()
    details: list[dict[str, Any]] = []

    intent_hits = 0
    answer_hits = 0
    sql_total = 0
    sql_hits = 0
    rag_total = 0
    rag_hits = 0
    oos_total = 0
    oos_hits = 0
    unjustified_count = 0
    latencies: list[float] = []
    llm_mode_seen = "local_demo"

    for case in BENCHMARK_DATASET:
        t0 = time.perf_counter()
        res = orchestrator.handle_question(case["question"], db=db, ro_db=ro_db)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies.append(elapsed_ms)
        llm_mode_seen = res.get("llm_mode", llm_mode_seen)

        pred_intent = res["intent"]
        intent_ok = pred_intent == case["expected_intent"]
        if intent_ok:
            intent_hits += 1

        data = res.get("data") or {}
        sources = res.get("sources") or []
        ans_ok = intent_ok and bool(res.get("answer"))

        if case["type"] == "sql":
            sql_total += 1
            if intent_ok and res.get("generated_sql") and data.get("row_count", 0) > 0:
                sql_hits += 1
            else:
                ans_ok = False
                unjustified_count += 1
        elif case["type"] == "rag":
            rag_total += 1
            expected_doc = case["expected_doc"]
            matched = any(expected_doc in (s.get("source_path") or "") for s in sources)
            if intent_ok and data.get("found") and matched:
                rag_hits += 1
            else:
                ans_ok = False
                unjustified_count += 1
        elif case["type"] == "oos":
            oos_total += 1
            if pred_intent == "OUT_OF_SCOPE":
                oos_hits += 1
            else:
                ans_ok = False
                unjustified_count += 1
        elif case["type"] == "copilot":
            actions = res.get("copilot_actions") or []
            if not any(a["action"] == case["expected_action"] for a in actions):
                ans_ok = False
                unjustified_count += 1
        else:
            for k in case.get("expected_keys", []):
                if k not in data:
                    ans_ok = False
            if not sources:
                unjustified_count += 1

        if ans_ok:
            answer_hits += 1

        actual_src = sources[0]["title"] if sources else ("OUT_OF_SCOPE" if pred_intent == "OUT_OF_SCOPE" else "None")
        details.append(
            {
                "question": case["question"],
                "expected_intent": case["expected_intent"],
                "predicted_intent": pred_intent,
                "expected_source": case["expected_source"],
                "actual_source": actual_src,
                "correct": bool(intent_ok and ans_ok),
                "response_time_ms": elapsed_ms,
                "answer_preview": (res.get("answer") or "")[:180],
            }
        )

    total = len(BENCHMARK_DATASET)
    metrics = {
        "run_name": run_name,
        "llm_mode": llm_mode_seen,
        "total_questions": total,
        "intent_accuracy": round(intent_hits / total, 4),
        "answer_accuracy": round(answer_hits / total, 4),
        "sql_execution_accuracy": round(sql_hits / max(sql_total, 1), 4),
        "rag_retrieval_quality": round(rag_hits / max(rag_total, 1), 4),
        "out_of_scope_accuracy": round(oos_hits / max(oos_total, 1), 4),
        "unjustified_response_rate": round(unjustified_count / total, 4),
        "avg_response_time_ms": round(sum(latencies) / max(len(latencies), 1), 2),
        "details": details,
        "executed_at": datetime.utcnow().isoformat() + "Z",
    }

    row = AIEvaluation(
        run_name=metrics["run_name"],
        llm_mode=metrics["llm_mode"],
        total_questions=metrics["total_questions"],
        intent_accuracy=metrics["intent_accuracy"],
        answer_accuracy=metrics["answer_accuracy"],
        sql_execution_accuracy=metrics["sql_execution_accuracy"],
        rag_retrieval_quality=metrics["rag_retrieval_quality"],
        out_of_scope_accuracy=metrics["out_of_scope_accuracy"],
        unjustified_response_rate=metrics["unjustified_response_rate"],
        avg_response_time_ms=metrics["avg_response_time_ms"],
        details_json=json.dumps(details, ensure_ascii=False),
        executed_at=datetime.utcnow(),
    )
    db.add(row)
    db.commit()
    return metrics
