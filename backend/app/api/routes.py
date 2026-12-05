from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import text
from sqlalchemy.orm import Session

from ai_engine.evaluation.evaluator import run_real_evaluation
from ai_engine.explainability.shap_service import get_shap_service
from ai_engine.llm.provider import get_llm_provider
from ai_engine.ml.pipeline import MLService
from ai_engine.orchestrator.orchestrator import AIOrchestrator
from ai_engine.rag.rag_service import RagService
from ai_engine.text_to_sql.sql_validator import SQLValidationError
from ai_engine.text_to_sql.text_to_sql_service import TextToSQLService
from ai_engine.what_if.simulator import WhatIfSimulator
from app.core.auth import create_access_token, get_current_user, require_roles, verify_password
from app.core.config import Settings, get_settings
from app.db.models import (
    AIEvaluation,
    ChatMessage,
    ChatSession,
    Product,
    ProductionLine,
    QualityInspection,
    User,
)
from app.db.session import get_db, get_ro_db
from app.schemas.api import (
    ChatAskRequest,
    EvaluationRunRequest,
    LocalXAIRequest,
    LoginRequest,
    PredictBatchRequest,
    PredictOneRequest,
    RagSearchRequest,
    ReportGenerateRequest,
    SQLQueryRequest,
    TokenResponse,
    UserProfile,
    WhatIfRequest,
)
from app.services.alerts_service import acknowledge_alert, list_alerts, refresh_smart_alerts
from app.services.analytics_service import (
    get_anomalies_breakdown,
    get_filter_options,
    get_kpis,
    get_trends,
    list_inspections_paginated,
)
from app.services.report_service import generate_quality_report_pdf

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)
_settings_for_limits = get_settings()


def _parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", ""))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Format de date invalide : {value}") from exc


@router.get("/health", tags=["System"])
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    ml = MLService()
    llm = get_llm_provider(settings)
    return {
        "status": "ok" if db_ok else "degraded",
        "app_name": settings.APP_NAME,
        "app_mode": settings.APP_MODE,
        "database_connected": db_ok,
        "ml_model_ready": ml.is_ready(),
        "llm_mode": llm.mode_name,
        "synthetic_demo_only": settings.APP_MODE == "demo",
    }


@router.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AUTH)
def login(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants invalides.",
        )
    token = create_access_token(subject=user.email, role=user.role, settings=settings)
    return TokenResponse(
        access_token=token,
        user=UserProfile(email=user.email, full_name=user.full_name, role=user.role),
    )


@router.get("/auth/me", response_model=UserProfile, tags=["Auth"])
def get_me(current_user: User = Depends(get_current_user)) -> UserProfile:
    return UserProfile(email=current_user.email, full_name=current_user.full_name, role=current_user.role)


@router.get("/analytics/filters", tags=["Analytics"])
def analytics_filters(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    return get_filter_options(db)


@router.get("/analytics/kpis", tags=["Analytics"])
def analytics_kpis(
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    min_risk: float | None = Query(default=None, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    return get_kpis(
        db,
        start_date=_parse_iso_dt(start_date),
        end_date=_parse_iso_dt(end_date),
        category=category,
        line_code=line_code,
        status=status_filter,
        min_risk=min_risk,
    )


@router.get("/analytics/trends", tags=["Analytics"])
def analytics_trends(
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    min_risk: float | None = Query(default=None, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    return get_trends(
        db,
        start_date=_parse_iso_dt(start_date),
        end_date=_parse_iso_dt(end_date),
        category=category,
        line_code=line_code,
        status=status_filter,
        min_risk=min_risk,
    )


@router.get("/analytics/anomalies", tags=["Analytics"])
def analytics_anomalies(
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    min_risk: float | None = Query(default=None, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    return get_anomalies_breakdown(
        db,
        start_date=_parse_iso_dt(start_date),
        end_date=_parse_iso_dt(end_date),
        category=category,
        line_code=line_code,
        status=status_filter,
        min_risk=min_risk,
    )


@router.get("/analytics/products", tags=["Analytics"])
def analytics_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    min_risk: float | None = Query(default=None, ge=0.0, le=1.0),
    predicted_only: bool = False,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    return list_inspections_paginated(
        db,
        page=page,
        page_size=page_size,
        start_date=_parse_iso_dt(start_date),
        end_date=_parse_iso_dt(end_date),
        category=category,
        line_code=line_code,
        status=status_filter,
        min_risk=min_risk,
        predicted_only=predicted_only,
        search=search,
    )


@router.post("/ml/predict", tags=["Machine Learning"])
def ml_predict_one(
    payload: PredictOneRequest,
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    ml = MLService()
    try:
        return ml.predict_one(payload.features.model_dump(), threshold=payload.threshold)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ml/predict-batch", tags=["Machine Learning"])
def ml_predict_batch(
    payload: PredictBatchRequest,
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    ml = MLService()
    try:
        preds = ml.predict_batch([x.model_dump() for x in payload.items], threshold=payload.threshold)
        return {"count": len(preds), "predictions": preds}
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/ml/metrics", tags=["Machine Learning"])
def ml_metrics(_: User = Depends(get_current_user)) -> dict[str, Any]:
    ml = MLService()
    try:
        return ml.get_metrics()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/xai/global", tags=["Explainable AI"])
def xai_global(
    top_n: int = Query(default=10, ge=1, le=12),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return get_shap_service().explain_global(top_n=top_n)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/xai/local", tags=["Explainable AI"])
def xai_local(
    payload: LocalXAIRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    if payload.features is not None:
        rec = payload.features.model_dump()
        meta: dict[str, Any] = {}
    elif payload.inspection_id is not None:
        row = (
            db.query(QualityInspection, Product, ProductionLine)
            .join(Product, QualityInspection.product_id == Product.id)
            .join(ProductionLine, Product.line_id == ProductionLine.id)
            .filter(QualityInspection.id == payload.inspection_id)
            .first()
        )
        if not row:
            raise HTTPException(status_code=404, detail=f"Inspection #{payload.inspection_id} introuvable.")
        insp, prod, line = row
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
        meta = {"inspection_id": insp.id, "sku": prod.sku, "product_name": prod.product_name}
    else:
        raise HTTPException(status_code=422, detail="Fournissez soit 'inspection_id', soit 'features'.")

    res = get_shap_service().explain_local(rec, threshold=payload.threshold)
    res["context"] = meta
    return res


@router.get("/chat/sessions", tags=["Chatbot & Orchestrator"])
def list_chat_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "session_uuid": s.session_uuid,
            "title": s.title,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in sessions
    ]


@router.get("/chat/sessions/{session_uuid}", tags=["Chatbot & Orchestrator"])
def get_chat_session_history(
    session_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    session = (
        db.query(ChatSession)
        .filter(ChatSession.session_uuid == session_uuid, ChatSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session introuvable.")
    return {
        "session_uuid": session.session_uuid,
        "title": session.title,
        "messages": [
            {
                "id": m.id,
                "sender": m.sender,
                "message_text": m.message_text,
                "intent": m.intent,
                "confidence": m.confidence,
                "llm_mode": m.llm_mode,
                "generated_sql": m.generated_sql,
                "sources": json.loads(m.sources_json) if m.sources_json else [],
                "copilot_actions": json.loads(m.copilot_actions_json) if m.copilot_actions_json else [],
                "created_at": m.created_at.isoformat(),
            }
            for m in session.messages
        ],
    }


@router.post("/chat/ask", tags=["Chatbot & Orchestrator"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AI)
def chat_ask(
    request: Request,
    payload: ChatAskRequest,
    db: Session = Depends(get_db),
    ro_db: Session = Depends(get_ro_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    session: ChatSession | None = None
    if payload.session_uuid:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.session_uuid == payload.session_uuid, ChatSession.user_id == current_user.id)
            .first()
        )
    if session is None:
        session = ChatSession(
            session_uuid=str(uuid.uuid4()),
            user_id=current_user.id,
            title=payload.question[:80],
        )
        db.add(session)
        db.flush()

    # Reconstruction du contexte conversationnel récent
    context: dict[str, Any] = {}
    for prev in reversed(session.messages[-6:]):
        m_sku = re.search(r"\b(WE-DEMO-\d{3})\b", prev.message_text.upper())
        if m_sku and "last_sku" not in context:
            context["last_sku"] = m_sku.group(1)
        m_id = re.search(r"inspection\s*#?(\d+)", prev.message_text.lower())
        if m_id and "last_inspection_id" not in context:
            context["last_inspection_id"] = int(m_id.group(1))

    db.add(ChatMessage(session_id=session.id, sender="user", message_text=payload.question))

    orchestrator = AIOrchestrator()
    res = orchestrator.handle_question(payload.question, db=db, ro_db=ro_db, context=context)

    db.add(
        ChatMessage(
            session_id=session.id,
            sender="assistant",
            message_text=res["answer"],
            intent=res["intent"],
            confidence=res["confidence"],
            llm_mode=res["llm_mode"],
            generated_sql=res.get("generated_sql"),
            sources_json=json.dumps(res.get("sources") or [], ensure_ascii=False),
            copilot_actions_json=json.dumps(res.get("copilot_actions") or [], ensure_ascii=False),
        )
    )
    session.updated_at = datetime.utcnow()
    db.commit()

    return {
        "session_uuid": session.session_uuid,
        **res,
    }


@router.post("/sql/query", tags=["Text-to-SQL"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AI)
def sql_query(
    request: Request,
    payload: SQLQueryRequest,
    ro_db: Session = Depends(get_ro_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    svc = TextToSQLService()
    try:
        return svc.run_query(payload.question, ro_db=ro_db, explicit_sql=payload.sql)
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Validation SQL refusée : {exc}") from exc


@router.post("/rag/search", tags=["RAG"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AI)
def rag_search(
    request: Request,
    payload: RagSearchRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    svc = RagService()
    return svc.answer_question(payload.question, db=db, top_k=payload.top_k)


@router.post("/rag/reindex", tags=["RAG"])
def rag_reindex(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> dict[str, int]:
    return RagService().index_demo_documents(db, force_reindex=True)


@router.get("/alerts", tags=["Smart Alerts"])
def get_alerts(
    severity: str | None = None,
    include_acknowledged: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    return list_alerts(db, severity=severity, include_acknowledged=include_acknowledged)


@router.post("/alerts/refresh", tags=["Smart Alerts"])
def post_refresh_alerts(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    return refresh_smart_alerts(db)


@router.post("/alerts/{alert_id}/ack", tags=["Smart Alerts"])
def post_ack_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "analyst")),
) -> dict[str, Any]:
    try:
        return acknowledge_alert(db, alert_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/what-if/simulate", tags=["What-if Simulation"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AI)
def what_if_simulate(
    request: Request,
    payload: WhatIfRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    sim = WhatIfSimulator()
    try:
        return sim.simulate_from_inspection(
            db,
            inspection_id=payload.inspection_id,
            product_sku=payload.product_sku,
            absolute_overrides=payload.absolute_overrides,
            percent_changes=payload.percent_changes,
            threshold=payload.threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reports/generate", tags=["Reports"])
def reports_generate(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    meta = generate_quality_report_pdf(
        db, title=payload.title, category=payload.category, line_code=payload.line_code
    )
    return {
        **meta,
        "download_url": f"{get_settings().API_V1_PREFIX}/reports/download/{meta['filename']}",
    }


@router.get("/reports/list", tags=["Reports"])
def reports_list(
    settings: Settings = Depends(get_settings),
    _: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    rdir = Path(settings.REPORTS_DIR)
    if not rdir.exists():
        return []
    files = sorted(rdir.glob("watts_demo_report_*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        {
            "filename": p.name,
            "size_bytes": p.stat().st_size,
            "download_url": f"{settings.API_V1_PREFIX}/reports/download/{p.name}",
        }
        for p in files[:20]
    ]


@router.get("/reports/download/{filename}", tags=["Reports"])
def reports_download(
    filename: str,
    settings: Settings = Depends(get_settings),
    _: User = Depends(get_current_user),
) -> FileResponse:
    if not re.fullmatch(r"watts_demo_report_\d{8}_\d{6}\.pdf", filename):
        raise HTTPException(status_code=400, detail="Nom de fichier rapport invalide.")
    base = Path(settings.REPORTS_DIR).resolve()
    target = (base / filename).resolve()
    if target.parent != base or not target.exists():
        raise HTTPException(status_code=404, detail="Rapport PDF introuvable.")
    return FileResponse(path=str(target), media_type="application/pdf", filename=filename)


@router.get("/evaluation/latest", tags=["AI Evaluation"])
def evaluation_latest(
    db: Session = Depends(get_db),
    ro_db: Session = Depends(get_ro_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    row = db.query(AIEvaluation).order_by(AIEvaluation.executed_at.desc()).first()
    if not row:
        return run_real_evaluation(db, ro_db, run_name="Évaluation Initiale Demo")
    return {
        "id": row.id,
        "run_name": row.run_name,
        "llm_mode": row.llm_mode,
        "total_questions": row.total_questions,
        "intent_accuracy": row.intent_accuracy,
        "answer_accuracy": row.answer_accuracy,
        "sql_execution_accuracy": row.sql_execution_accuracy,
        "rag_retrieval_quality": row.rag_retrieval_quality,
        "out_of_scope_accuracy": row.out_of_scope_accuracy,
        "unjustified_response_rate": row.unjustified_response_rate,
        "avg_response_time_ms": row.avg_response_time_ms,
        "details": json.loads(row.details_json),
        "executed_at": row.executed_at.isoformat() + "Z",
    }


@router.post("/evaluation/run", tags=["AI Evaluation"])
@limiter.limit(_settings_for_limits.RATE_LIMIT_AI)
def evaluation_run(
    request: Request,
    payload: EvaluationRunRequest,
    db: Session = Depends(get_db),
    ro_db: Session = Depends(get_ro_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    return run_real_evaluation(db, ro_db, run_name=payload.run_name)
