from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.db.models import MLPrediction, Product, ProductionLine, QualityInspection, SmartAlert


def refresh_smart_alerts(
    db: Session,
    failure_rate_threshold_pct: float = 20.0,
    ml_risk_threshold_pct: float = 22.0,
    temp_zscore_threshold: float = 1.5,
) -> list[dict[str, Any]]:
    """
    Computes genuine Smart Alerts from Demo data, clearly separating:
    - CONFIRMED_FAILURE_SPIKE / CATEGORY_RISK (confirmed defective rate above threshold)
    - STATISTICAL_ANOMALY / SENSOR_DRIFT (recent statistical z-score drift vs historical baseline)
    """
    max_date = db.query(func.max(QualityInspection.inspected_at)).scalar()
    if max_date is None:
        return []

    recent_cutoff = max_date - timedelta(days=14)
    generated: list[SmartAlert] = []

    # 1. Taux de défaillance confirmé par catégorie (défaillance confirmée)
    cat_rows = (
        db.query(
            Product.category,
            func.count(QualityInspection.id).label("total"),
            func.sum(case((QualityInspection.is_defective.is_(True), 1), else_=0)).label("defective"),
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .group_by(Product.category)
        .all()
    )
    for cat, total, defective in cat_rows:
        rate = 100.0 * int(defective or 0) / max(int(total or 0), 1)
        if rate >= failure_rate_threshold_pct:
            sev = "CRITICAL" if rate >= 28.0 else "HIGH"
            generated.append(
                SmartAlert(
                    alert_code=f"ALT-CAT-{cat.upper().replace(' ', '_')}",
                    alert_type="CATEGORY_RISK",
                    severity=sev,
                    category=cat,
                    line_code=None,
                    title=f"Taux de défaillance confirmé élevé : {cat}",
                    description=(
                        f"La catégorie '{cat}' présente {int(defective)} défaillances confirmées sur "
                        f"{int(total)} inspections ({rate:.1f}%), dépassant le seuil de {failure_rate_threshold_pct:.1f}%."
                    ),
                    justification=(
                        "Défaillance confirmée : calcul SQL exact basé sur le statut qualité réel (is_defective=TRUE)."
                    ),
                    metric_value=round(rate, 2),
                    threshold_value=failure_rate_threshold_pct,
                    is_acknowledged=False,
                    detected_at=datetime.utcnow(),
                )
            )

    # 2. Concentration de prédictions ML positives par ligne (fenêtre récente 14j)
    line_rows = (
        db.query(
            ProductionLine.line_code,
            func.count(QualityInspection.id).label("total"),
            func.sum(case((QualityInspection.is_defective.is_(True), 1), else_=0)).label("defective"),
            func.sum(case((MLPrediction.predicted_defective.is_(True), 1), else_=0)).label("ml_pos"),
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
        .filter(QualityInspection.inspected_at >= recent_cutoff)
        .group_by(ProductionLine.line_code)
        .all()
    )
    for lcode, total, defective, ml_pos in line_rows:
        tot = max(int(total or 0), 1)
        def_rate = 100.0 * int(defective or 0) / tot
        ml_rate = 100.0 * int(ml_pos or 0) / tot
        if def_rate >= failure_rate_threshold_pct:
            generated.append(
                SmartAlert(
                    alert_code=f"ALT-SPIKE-{lcode}",
                    alert_type="CONFIRMED_FAILURE_SPIKE",
                    severity="CRITICAL" if def_rate >= 28.0 else "HIGH",
                    category=None,
                    line_code=lcode,
                    title=f"Pic de défaillances confirmées sur {lcode} (14 derniers jours)",
                    description=(
                        f"La ligne {lcode} enregistre {def_rate:.1f}% de défaillances confirmées "
                        f"sur la fenêtre récente ({int(defective)}/{tot} inspections)."
                    ),
                    justification="Défaillance confirmée mesurée sur les 14 derniers jours par rapport au seuil configuré.",
                    metric_value=round(def_rate, 2),
                    threshold_value=failure_rate_threshold_pct,
                    is_acknowledged=False,
                    detected_at=datetime.utcnow(),
                )
            )
        elif ml_rate >= ml_risk_threshold_pct:
            generated.append(
                SmartAlert(
                    alert_code=f"ALT-MLRISK-{lcode}",
                    alert_type="STATISTICAL_ANOMALY",
                    severity="WARNING",
                    category=None,
                    line_code=lcode,
                    title=f"Concentration inhabituelle de prédictions à risque sur {lcode}",
                    description=(
                        f"Le modèle ML classe {ml_rate:.1f}% des inspections récentes de {lcode} "
                        f"au-dessus du seuil de risque (seuil d'alerte : {ml_risk_threshold_pct:.1f}%)."
                    ),
                    justification="Anomalie prédictive / statistique (ne signifie pas que toutes ces pièces sont déjà confirmées défectueuses).",
                    metric_value=round(ml_rate, 2),
                    threshold_value=ml_risk_threshold_pct,
                    is_acknowledged=False,
                    detected_at=datetime.utcnow(),
                )
            )

    # 3. Dérive statistique thermique récente vs historique par ligne (Z-score / écart)
    all_insp = (
        db.query(
            ProductionLine.line_code,
            QualityInspection.inspected_at,
            QualityInspection.temperature_c,
            QualityInspection.vibration_mms,
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .all()
    )
    by_line: dict[str, dict[str, list[float]]] = {}
    for lcode, dt, temp, vib in all_insp:
        bucket = by_line.setdefault(lcode, {"hist_temp": [], "rec_temp": []})
        if dt >= recent_cutoff:
            bucket["rec_temp"].append(temp)
        else:
            bucket["hist_temp"].append(temp)

    for lcode, vals in by_line.items():
        if len(vals["hist_temp"]) >= 10 and len(vals["rec_temp"]) >= 5:
            hist_mean = sum(vals["hist_temp"]) / len(vals["hist_temp"])
            hist_var = sum((x - hist_mean) ** 2 for x in vals["hist_temp"]) / len(vals["hist_temp"])
            hist_std = max(hist_var ** 0.5, 1.0)
            rec_mean = sum(vals["rec_temp"]) / len(vals["rec_temp"])
            # Écart standardisé (Cohen's d / shift normalisé)
            shift = (rec_mean - hist_mean) / hist_std
            if shift >= 0.75 or (rec_mean - hist_mean) >= 5.0:
                generated.append(
                    SmartAlert(
                        alert_code=f"ALT-DRIFT-TEMP-{lcode}",
                        alert_type="SENSOR_DRIFT",
                        severity="HIGH" if shift >= 1.1 else "WARNING",
                        category=None,
                        line_code=lcode,
                        title=f"Dérive statistique de température détectée sur {lcode}",
                        description=(
                            f"Température moyenne récente {rec_mean:.1f} °C contre {hist_mean:.1f} °C "
                            f"historiquement (+{rec_mean - hist_mean:.1f} °C, écart normalisé {shift:.2f}σ)."
                        ),
                        justification=(
                            "Anomalie statistique de capteur (dérive de moyenne) — requiert une inspection préventive "
                            "avant apparition éventuelle de défauts."
                        ),
                        metric_value=round(rec_mean, 2),
                        threshold_value=round(hist_mean + 4.0, 2),
                        is_acknowledged=False,
                        detected_at=datetime.utcnow(),
                    )
                )

    # Upsert idempotent des alertes actives
    existing_map = {a.alert_code: a for a in db.query(SmartAlert).all()}
    for item in generated:
        if item.alert_code in existing_map:
            ex = existing_map[item.alert_code]
            ex.alert_type = item.alert_type
            ex.severity = item.severity
            ex.title = item.title
            ex.description = item.description
            ex.justification = item.justification
            ex.metric_value = item.metric_value
            ex.threshold_value = item.threshold_value
            ex.detected_at = item.detected_at
        else:
            db.add(item)
    db.commit()

    return list_alerts(db)


def list_alerts(db: Session, severity: str | None = None, include_acknowledged: bool = True) -> list[dict[str, Any]]:
    q = db.query(SmartAlert)
    if severity:
        q = q.filter(SmartAlert.severity == severity.upper())
    if not include_acknowledged:
        q = q.filter(SmartAlert.is_acknowledged.is_(False))
    rows = q.order_by(SmartAlert.is_acknowledged.asc(), SmartAlert.detected_at.desc()).all()
    return [
        {
            "id": a.id,
            "alert_code": a.alert_code,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "category": a.category,
            "line_code": a.line_code,
            "title": a.title,
            "description": a.description,
            "justification": a.justification,
            "metric_value": a.metric_value,
            "threshold_value": a.threshold_value,
            "is_acknowledged": a.is_acknowledged,
            "detected_at": a.detected_at.isoformat(),
        }
        for a in rows
    ]


def acknowledge_alert(db: Session, alert_id: int) -> dict[str, Any]:
    alert = db.query(SmartAlert).filter(SmartAlert.id == alert_id).first()
    if not alert:
        raise ValueError(f"Alerte #{alert_id} introuvable.")
    alert.is_acknowledged = True
    db.commit()
    db.refresh(alert)
    return {
        "id": alert.id,
        "alert_code": alert.alert_code,
        "is_acknowledged": alert.is_acknowledged,
    }
