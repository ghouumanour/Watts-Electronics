from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from ai_engine.explainability.shap_service import get_shap_service
from ai_engine.llm.provider import get_llm_provider, synthesize_grounded_response
from ai_engine.ml.pipeline import MLService
from ai_engine.rag.rag_service import RagService
from ai_engine.text_to_sql.sql_validator import SQLValidationError
from ai_engine.text_to_sql.text_to_sql_service import TextToSQLService
from ai_engine.what_if.simulator import WhatIfSimulator
from app.core.config import get_settings
from app.db.models import MLPrediction, Product, ProductionLine, QualityInspection
from app.services.alerts_service import list_alerts, refresh_smart_alerts
from app.services.analytics_service import get_anomalies_breakdown, get_kpis
from app.services.report_service import generate_quality_report_pdf

ALLOWED_INTENTS = {
    "DATA_QUERY",
    "STATISTICS",
    "PREDICTION",
    "EXPLANATION",
    "DOCUMENT_SEARCH",
    "DASHBOARD_ACTION",
    "ALERT_ANALYSIS",
    "WHAT_IF",
    "REPORT_GENERATION",
    "OUT_OF_SCOPE",
}

ALLOWED_COPILOT_ACTIONS = {
    "FILTER_STATUS",
    "FILTER_CATEGORY",
    "FILTER_LINE",
    "FILTER_MIN_RISK",
    "FILTER_DATE_RANGE",
    "SHOW_PREDICTED_ONLY",
    "SHOW_ANOMALIES",
    "OPEN_TAB",
    "RESET_FILTERS",
}

VALID_CATEGORIES = {
    "Power Modules",
    "Smart Sensors",
    "Motor Controllers",
    "IoT Gateways",
    "Safety Relays",
}

OUT_OF_SCOPE_KEYWORDS = (
    "météo",
    "meteo",
    "weather",
    "football",
    "recette",
    "cuisine",
    "poème",
    "poeme",
    "blague",
    "bitcoin",
    "bourse",
    "cinéma",
    "cinema",
    "musique",
    "capitale de",
    "président",
    "president",
)


class AIOrchestrator:
    """
    Central AI decision engine:
    - Classifies user intent into 10 authorized intents (including OUT_OF_SCOPE)
    - Resolves conversational context (e.g. last SKU / inspection ID)
    - Routes strictly through validated backend/AI services (never arbitrary code execution)
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.ml_service = MLService()
        self.shap_service = get_shap_service()
        self.sql_service = TextToSQLService()
        self.rag_service = RagService()
        self.what_if = WhatIfSimulator(self.ml_service)

    @staticmethod
    def _extract_sku(text: str) -> str | None:
        m = re.search(r"\b(WE-DEMO-\d{3})\b", text.upper())
        return m.group(1) if m else None

    @staticmethod
    def _extract_inspection_id(text: str) -> int | None:
        m = re.search(r"(?:inspection|id|#)\s*#?(\d+)", text.lower())
        return int(m.group(1)) if m else None

    def classify_intent(self, question: str) -> tuple[str, float]:
        q = question.lower().strip()

        # 1. Détection explicite hors périmètre
        if any(kw in q for kw in OUT_OF_SCOPE_KEYWORDS):
            return "OUT_OF_SCOPE", 0.96

        # 2. Génération de rapport PDF
        if any(kw in q for kw in ("rapport", "pdf", "compte-rendu", "compte rendu", "exporte le bilan")):
            return "REPORT_GENERATION", 0.94

        # 3. Simulation What-if
        if any(
            kw in q
            for kw in (
                "what-if",
                "what if",
                "que se passe-t-il si",
                "que se passerait-il si",
                "simule",
                "simulation",
                "si la température",
                "si la vibration",
                "si la maintenance",
                "augmentait de",
                "diminuait de",
            )
        ):
            return "WHAT_IF", 0.94

        # 4. Actions Dashboard Copilot
        if any(
            kw in q
            for kw in (
                "affiche uniquement",
                "affiche les produits",
                "filtre",
                "filtrer",
                "réinitialise",
                "reinitialise",
                "reset les filtres",
                "montre uniquement",
                "montre les anomalies",
                "ouvre l'onglet",
                "affiche le risque supérieur",
            )
        ):
            return "DASHBOARD_ACTION", 0.93

        # 5. Explication SHAP / XAI
        if any(
            kw in q
            for kw in (
                "shap",
                "pourquoi ce produit",
                "pourquoi cet",
                "pourquoi est-il",
                "facteurs",
                "explication",
                "explique la prédiction",
                "variables influentes",
                "considéré comme risqué",
                "considere comme risque",
                "considéré comme défaillant",
            )
        ):
            return "EXPLANATION", 0.93

        # 6. Smart Alerts
        if any(kw in q for kw in ("alerte", "alertes", "dérive", "derive", "seuil dépassé", "notification")):
            return "ALERT_ANALYSIS", 0.92

        # 7. Prédiction ML directe
        if any(
            kw in q
            for kw in (
                "prédiction ml",
                "prediction ml",
                "prédire",
                "predire",
                "prédis",
                "probabilité de défaillance pour",
                "calcule le risque du produit",
                "score de risque pour",
            )
        ):
            return "PREDICTION", 0.91

        # 8. Recherche documentaire RAG
        if any(
            kw in q
            for kw in (
                "documentation",
                "procédure",
                "procedure",
                "méthodologie",
                "methodologie",
                "définition",
                "definition",
                "comment fonctionne",
                "que dit le guide",
                "règle métier",
                "regle metier",
                "seuil recommandé",
                "quel est le seuil",
                "selon la doc",
                "causalité",
                "causalite",
            )
        ):
            return "DOCUMENT_SEARCH", 0.90

        # 9. Requête analytique SQL (classements, listes, top N, par catégorie/ligne, anomalies fréquentes)
        if any(
            kw in q
            for kw in (
                "quels produits",
                "quelles anomalies",
                "les plus fréquentes",
                "les plus frequentes",
                "plus grand risque",
                "par catégorie",
                "par categorie",
                "par ligne",
                "top ",
                "liste des",
                "requête sql",
                "drop ",
                "delete ",
                "insert ",
                "update ",
                "users",
            )
        ):
            return "DATA_QUERY", 0.90

        # 10. Statistiques & KPI globaux
        if any(
            kw in q
            for kw in (
                "combien",
                "taux de défaillance",
                "taux de defaillance",
                "kpi",
                "statistique",
                "résume",
                "resume",
                "bilan",
                "nombre de produits",
                "taux de prédiction",
                "taux de prediction",
                "période",
                "periode",
            )
        ):
            return "STATISTICS", 0.91

        # Si mots-clés industriels présents sans correspondance précise -> RAG puis fallback
        if any(
            kw in q
            for kw in ("produit", "capteur", "température", "vibration", "soudure", "ligne", "qualité", "défaill")
        ):
            return "DATA_QUERY", 0.72

        return "OUT_OF_SCOPE", 0.68

    def _resolve_target_inspection(
        self, db: Session, question: str, context: dict[str, Any] | None
    ) -> tuple[QualityInspection, Product, ProductionLine]:
        sku = self._extract_sku(question) or (context or {}).get("last_sku")
        insp_id = self._extract_inspection_id(question) or (context or {}).get("last_inspection_id")

        q = (
            db.query(QualityInspection, Product, ProductionLine)
            .join(Product, QualityInspection.product_id == Product.id)
            .join(ProductionLine, Product.line_id == ProductionLine.id)
            .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
        )
        if insp_id is not None:
            row = q.filter(QualityInspection.id == int(insp_id)).first()
            if row:
                return row
        if sku:
            row = q.filter(Product.sku == sku).order_by(QualityInspection.inspected_at.desc()).first()
            if row:
                return row

        # Par défaut, prend l'inspection à risque le plus élevé pour la démo
        row = q.order_by(MLPrediction.failure_probability.desc(), QualityInspection.id.desc()).first()
        if not row:
            raise ValueError("Aucune inspection disponible en base Demo.")
        return row

    @staticmethod
    def _parse_copilot_actions(question: str) -> list[dict[str, Any]]:
        q = question.lower()
        actions: list[dict[str, Any]] = []

        if "réinitialise" in q or "reinitialise" in q or "reset" in q:
            actions.append({"action": "RESET_FILTERS", "params": {}})
            return actions

        if "défaillant" in q or "defaillant" in q:
            actions.append({"action": "FILTER_STATUS", "params": {"status": "DEFAILLANT"}})
        elif "conforme" in q:
            actions.append({"action": "FILTER_STATUS", "params": {"status": "CONFORME"}})

        if "prédiction" in q or "prediction" in q or "prédits" in q or "predits" in q:
            actions.append({"action": "SHOW_PREDICTED_ONLY", "params": {"predicted_only": True}})

        risk_match = re.search(r"(\d{1,3})\s*%", q)
        if risk_match and ("risque" in q or "score" in q or "probabilit" in q):
            pct = max(0, min(100, int(risk_match.group(1))))
            actions.append({"action": "FILTER_MIN_RISK", "params": {"min_risk": round(pct / 100.0, 2)}})

        if "mois dernier" in q or "30 jours" in q:
            actions.append({"action": "FILTER_DATE_RANGE", "params": {"days": 30}})
        elif "7 jours" in q or "semaine" in q:
            actions.append({"action": "FILTER_DATE_RANGE", "params": {"days": 7}})

        for cat in VALID_CATEGORIES:
            if cat.lower() in q:
                actions.append({"action": "FILTER_CATEGORY", "params": {"category": cat}})

        line_match = re.search(r"\b(line-[abcd])\b", q, flags=re.IGNORECASE)
        if line_match:
            actions.append({"action": "FILTER_LINE", "params": {"line_code": line_match.group(1).upper()}})

        if "anomalie" in q or "anomalies" in q:
            actions.append({"action": "SHOW_ANOMALIES", "params": {"focus": "anomalies"}})

        if "alerte" in q:
            actions.append({"action": "OPEN_TAB", "params": {"tab": "alerts"}})

        # Validation stricte contre la liste blanche
        validated = [a for a in actions if a["action"] in ALLOWED_COPILOT_ACTIONS]
        if not validated:
            validated = [{"action": "OPEN_TAB", "params": {"tab": "dashboard"}}]
        return validated

    @staticmethod
    def _parse_what_if_changes(question: str) -> tuple[dict[str, float], dict[str, float]]:
        q = question.lower()
        pct_changes: dict[str, float] = {}
        abs_overrides: dict[str, float] = {}

        pct_match = re.search(r"([+-]?\d+(?:[.,]\d+)?)\s*%", q)
        pct_val = float(pct_match.group(1).replace(",", ".")) if pct_match else 10.0
        if any(w in q for w in ("diminue", "baisse", "réduit", "reduit", "moins")):
            pct_val = -abs(pct_val)
        elif any(w in q for w in ("augmente", "hausse", "monte", "plus")):
            pct_val = abs(pct_val)

        if "température" in q or "temperature" in q:
            pct_changes["temperature_c"] = pct_val
        elif "vibration" in q:
            pct_changes["vibration_mms"] = pct_val
        elif "soudure" in q:
            pct_changes["solder_quality_score"] = pct_val
        elif "maintenance" in q:
            pct_changes["maintenance_age_days"] = pct_val
        elif "tension" in q or "voltage" in q:
            pct_changes["voltage_v"] = pct_val
        else:
            pct_changes["temperature_c"] = pct_val

        return abs_overrides, pct_changes

    def handle_question(
        self,
        question: str,
        db: Session,
        ro_db: Session,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        intent, confidence = self.classify_intent(question)
        provider = get_llm_provider(self.settings)
        updated_context = dict(context or {})

        if intent == "OUT_OF_SCOPE":
            return {
                "intent": "OUT_OF_SCOPE",
                "confidence": confidence,
                "answer": (
                    "Cette question sort du périmètre de Watts AI Copilot (analytique qualité, maintenance prédictive, "
                    "ML/SHAP, Text-to-SQL, documentation RAG, alertes, simulations What-if et rapports PDF sur données Demo)."
                ),
                "data": None,
                "generated_sql": None,
                "sources": [],
                "copilot_actions": [],
                "llm_mode": "local_demo",
                "context": updated_context,
            }

        if intent == "STATISTICS":
            kpis = get_kpis(db)
            breakdown = get_anomalies_breakdown(db)
            top_cat = breakdown["by_category"][0] if breakdown["by_category"] else None
            facts = (
                f"Voici les indicateurs calculés en temps réel sur la base Demo synthétique :\n"
                f"- **Inspections analysées** : {kpis['total_inspections']} (sur {kpis['distinct_products']} produits distincts)\n"
                f"- **Produits conformes** : {kpis['conforming_count']}\n"
                f"- **Produits défaillants** : {kpis['defective_count']}\n"
                f"- **Taux de défaillance confirmé** : {kpis['failure_rate_pct']}%\n"
                f"- **Prédictions ML positives** : {kpis['ml_predicted_defective_count']} ({kpis['ml_positive_rate_pct']}%)\n"
                f"- **Alertes actives** : {kpis['active_alerts_count']}"
            )
            if top_cat:
                facts += f"\n- **Catégorie la plus exposée** : {top_cat['category']} ({top_cat['failure_rate_pct']}%)"
            answer, llm_mode = synthesize_grounded_response(provider, question, facts)
            return {
                "intent": "STATISTICS",
                "confidence": confidence,
                "answer": answer,
                "data": {"kpis": kpis, "top_category": top_cat},
                "generated_sql": None,
                "sources": [{"title": "Analytics Service SQL (Demo)", "source_path": "backend/analytics"}],
                "copilot_actions": [],
                "llm_mode": llm_mode,
                "context": updated_context,
            }

        if intent == "DATA_QUERY":
            try:
                sql_res = self.sql_service.run_query(question, ro_db=ro_db)
                answer, llm_mode = synthesize_grounded_response(provider, question, sql_res["answer"])
                return {
                    "intent": "DATA_QUERY",
                    "confidence": confidence,
                    "answer": answer,
                    "data": {"columns": sql_res["columns"], "rows": sql_res["rows"], "row_count": sql_res["row_count"]},
                    "generated_sql": sql_res["sql"],
                    "sources": [
                        {"title": f"Text-to-SQL READ-ONLY ({', '.join(sql_res['tables_used'])})", "source_path": "watts_demo_ro"}
                    ],
                    "copilot_actions": [],
                    "llm_mode": llm_mode,
                    "context": updated_context,
                }
            except SQLValidationError as exc:
                return {
                    "intent": "DATA_QUERY",
                    "confidence": confidence,
                    "answer": f"Requête bloquée par la sécurité Text-to-SQL : {exc}",
                    "data": None,
                    "generated_sql": None,
                    "sources": [],
                    "copilot_actions": [],
                    "llm_mode": "security_guard",
                    "context": updated_context,
                }

        if intent == "PREDICTION":
            insp, prod, line = self._resolve_target_inspection(db, question, updated_context)
            updated_context["last_sku"] = prod.sku
            updated_context["last_inspection_id"] = insp.id
            rec = {
                "temperature_c": insp.temperature_c,
                "vibration_mms": insp.vibration_mms,
                "voltage_v": insp.voltage_v,
                "current_a": insp.current_a,
                "humidity_pct": insp.humidity_pct,
                "cycle_time_sec": insp.cycle_time_sec,
                "solder_quality_score": insp.solder_quality_score,
                "ambient_noise_db": insp.ambient_noise_db,
                "operating_hours": insp.operating_hours,
                "maintenance_age_days": insp.maintenance_age_days,
                "category": prod.category,
                "line_code": line.line_code,
            }
            pred = self.ml_service.predict_one(rec)
            facts = (
                f"Prédiction ML Demo pour **{prod.sku}** ({prod.product_name}, inspection #{insp.id}, ligne {line.line_code}) :\n"
                f"- **Probabilité de défaillance** : {pred['failure_probability']*100:.1f}%\n"
                f"- **Classe prédite** : {'DÉFAILLANT' if pred['predicted_defective'] else 'CONFORME'} (seuil {pred['threshold_used']})\n"
                f"- **Niveau de risque** : {pred['risk_level']}\n"
                f"- *Note : Modèle Demo entraîné sur données synthétiques.*"
            )
            answer, llm_mode = synthesize_grounded_response(provider, question, facts)
            return {
                "intent": "PREDICTION",
                "confidence": confidence,
                "answer": answer,
                "data": {"sku": prod.sku, "inspection_id": insp.id, "prediction": pred},
                "generated_sql": None,
                "sources": [{"title": f"ML Service ({pred['model_version']})", "source_path": "ai_engine/ml"}],
                "copilot_actions": [],
                "llm_mode": llm_mode,
                "context": updated_context,
            }

        if intent == "EXPLANATION":
            insp, prod, line = self._resolve_target_inspection(db, question, updated_context)
            updated_context["last_sku"] = prod.sku
            updated_context["last_inspection_id"] = insp.id
            rec = {
                "temperature_c": insp.temperature_c,
                "vibration_mms": insp.vibration_mms,
                "voltage_v": insp.voltage_v,
                "current_a": insp.current_a,
                "humidity_pct": insp.humidity_pct,
                "cycle_time_sec": insp.cycle_time_sec,
                "solder_quality_score": insp.solder_quality_score,
                "ambient_noise_db": insp.ambient_noise_db,
                "operating_hours": insp.operating_hours,
                "maintenance_age_days": insp.maintenance_age_days,
                "category": prod.category,
                "line_code": line.line_code,
            }
            xai = self.shap_service.explain_local(rec)
            facts = (
                f"Explication SHAP pour **{prod.sku}** ({prod.product_name}, inspection #{insp.id}) :\n"
                f"{xai['natural_language_explanation']}"
            )
            answer, llm_mode = synthesize_grounded_response(provider, question, facts)
            return {
                "intent": "EXPLANATION",
                "confidence": confidence,
                "answer": answer,
                "data": {"sku": prod.sku, "inspection_id": insp.id, "xai": xai},
                "generated_sql": None,
                "sources": [{"title": "Explainable AI — SHAP TreeExplainer", "source_path": "ai_engine/explainability"}],
                "copilot_actions": [],
                "llm_mode": llm_mode,
                "context": updated_context,
            }

        if intent == "DOCUMENT_SEARCH":
            rag_res = self.rag_service.answer_question(question, db)
            return {
                "intent": "DOCUMENT_SEARCH",
                "confidence": confidence,
                "answer": rag_res["answer"],
                "data": {"found": rag_res["found"]},
                "generated_sql": None,
                "sources": rag_res["sources"],
                "copilot_actions": [],
                "llm_mode": rag_res["llm_mode"],
                "context": updated_context,
            }

        if intent == "DASHBOARD_ACTION":
            actions = self._parse_copilot_actions(question)
            desc = ", ".join(f"{a['action']}({json.dumps(a['params'])})" for a in actions)
            return {
                "intent": "DASHBOARD_ACTION",
                "confidence": confidence,
                "answer": f"Action Dashboard Copilot validée et appliquée : {desc}.",
                "data": {"actions": actions},
                "generated_sql": None,
                "sources": [{"title": "Dashboard Copilot Allowlist", "source_path": "ai_engine/orchestrator"}],
                "copilot_actions": actions,
                "llm_mode": "local_demo",
                "context": updated_context,
            }

        if intent == "ALERT_ANALYSIS":
            alerts = list_alerts(db)
            if not alerts:
                alerts = refresh_smart_alerts(db)
            if not alerts:
                facts = "Aucune alerte intelligente active n'est détectée actuellement."
            else:
                lines_txt = [
                    f"- **[{a['severity']}] {a['title']}** ({a['alert_type']}) : {a['description']}"
                    for a in alerts[:5]
                ]
                facts = f"{len(alerts)} alerte(s) détectée(s) :\n" + "\n".join(lines_txt)
            answer, llm_mode = synthesize_grounded_response(provider, question, facts)
            return {
                "intent": "ALERT_ANALYSIS",
                "confidence": confidence,
                "answer": answer,
                "data": {"alerts": alerts[:5], "total_alerts": len(alerts)},
                "generated_sql": None,
                "sources": [{"title": "Smart Alerts Service", "source_path": "backend/alerts"}],
                "copilot_actions": [{"action": "OPEN_TAB", "params": {"tab": "alerts"}}],
                "llm_mode": llm_mode,
                "context": updated_context,
            }

        if intent == "WHAT_IF":
            insp, prod, _ = self._resolve_target_inspection(db, question, updated_context)
            updated_context["last_sku"] = prod.sku
            updated_context["last_inspection_id"] = insp.id
            abs_ov, pct_chg = self._parse_what_if_changes(question)
            sim = self.what_if.simulate_from_inspection(
                db, inspection_id=insp.id, absolute_overrides=abs_ov, percent_changes=pct_chg
            )
            answer, llm_mode = synthesize_grounded_response(
                provider, question, f"Produit {prod.sku} (inspection #{insp.id}) — {sim['interpretation']}"
            )
            return {
                "intent": "WHAT_IF",
                "confidence": confidence,
                "answer": answer,
                "data": sim,
                "generated_sql": None,
                "sources": [{"title": "What-if In-Memory Simulator", "source_path": "ai_engine/what_if"}],
                "copilot_actions": [],
                "llm_mode": llm_mode,
                "context": updated_context,
            }

        # REPORT_GENERATION
        pdf_meta = generate_quality_report_pdf(db)
        return {
            "intent": "REPORT_GENERATION",
            "confidence": confidence,
            "answer": (
                f"Rapport PDF généré avec succès : **{pdf_meta['filename']}** "
                f"({pdf_meta['size_bytes']} octets). Vous pouvez le télécharger depuis l'onglet Rapports."
            ),
            "data": pdf_meta,
            "generated_sql": None,
            "sources": [{"title": "PDF Report Generator (ReportLab)", "source_path": "backend/reports"}],
            "copilot_actions": [{"action": "OPEN_TAB", "params": {"tab": "reports"}}],
            "llm_mode": pdf_meta["llm_mode"],
            "context": updated_context,
        }
