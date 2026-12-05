from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.db.models import MLPrediction, Product, ProductionLine, QualityInspection, SmartAlert


def _apply_common_filters(
    query: Any,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status: str | None = None,
    min_risk: float | None = None,
    search: str | None = None,
) -> Any:
    if start_date is not None:
        query = query.filter(QualityInspection.inspected_at >= start_date)
    if end_date is not None:
        query = query.filter(QualityInspection.inspected_at <= end_date)
    if category:
        query = query.filter(Product.category == category)
    if line_code:
        query = query.filter(ProductionLine.line_code == line_code)
    if status and status.upper() in ("CONFORME", "DEFAILLANT"):
        query = query.filter(QualityInspection.status == status.upper())
    if min_risk is not None:
        query = query.filter(MLPrediction.failure_probability >= float(min_risk))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Product.sku.ilike(pattern)) | (Product.product_name.ilike(pattern))
        )
    return query


def get_kpis(
    db: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status: str | None = None,
    min_risk: float | None = None,
) -> dict[str, Any]:
    q = (
        db.query(
            func.count(QualityInspection.id).label("total"),
            func.sum(case((QualityInspection.is_defective.is_(False), 1), else_=0)).label("conforming"),
            func.sum(case((QualityInspection.is_defective.is_(True), 1), else_=0)).label("defective"),
            func.avg(QualityInspection.temperature_c).label("avg_temp"),
            func.avg(QualityInspection.vibration_mms).label("avg_vib"),
            func.avg(QualityInspection.solder_quality_score).label("avg_solder"),
            func.sum(case((MLPrediction.predicted_defective.is_(True), 1), else_=0)).label("ml_pos"),
            func.avg(MLPrediction.failure_probability).label("avg_ml_prob"),
            func.count(func.distinct(Product.id)).label("distinct_products"),
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
    )
    q = _apply_common_filters(
        q,
        start_date=start_date,
        end_date=end_date,
        category=category,
        line_code=line_code,
        status=status,
        min_risk=min_risk,
    )
    row = q.one()
    total = int(row.total or 0)
    conforming = int(row.conforming or 0)
    defective = int(row.defective or 0)
    ml_pos = int(row.ml_pos or 0)

    failure_rate = round((100.0 * defective / total), 2) if total > 0 else 0.0
    ml_positive_rate = round((100.0 * ml_pos / total), 2) if total > 0 else 0.0
    active_alerts = db.query(func.count(SmartAlert.id)).filter(SmartAlert.is_acknowledged.is_(False)).scalar() or 0

    return {
        "total_inspections": total,
        "distinct_products": int(row.distinct_products or 0),
        "conforming_count": conforming,
        "defective_count": defective,
        "failure_rate_pct": failure_rate,
        "ml_predicted_defective_count": ml_pos,
        "ml_positive_rate_pct": ml_positive_rate,
        "avg_failure_probability": round(float(row.avg_ml_prob or 0.0), 4),
        "avg_temperature_c": round(float(row.avg_temp or 0.0), 2),
        "avg_vibration_mms": round(float(row.avg_vib or 0.0), 2),
        "avg_solder_quality": round(float(row.avg_solder or 0.0), 2),
        "active_alerts_count": int(active_alerts),
    }


def get_trends(
    db: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status: str | None = None,
    min_risk: float | None = None,
) -> list[dict[str, Any]]:
    q = (
        db.query(
            QualityInspection.inspected_at,
            QualityInspection.is_defective,
            MLPrediction.predicted_defective,
            MLPrediction.failure_probability,
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
    )
    q = _apply_common_filters(
        q,
        start_date=start_date,
        end_date=end_date,
        category=category,
        line_code=line_code,
        status=status,
        min_risk=min_risk,
    )
    rows = q.order_by(QualityInspection.inspected_at.asc()).all()

    buckets: dict[str, dict[str, Any]] = {}
    for insp_at, is_def, pred_def, prob in rows:
        day_key = insp_at.strftime("%Y-%m-%d")
        if day_key not in buckets:
            buckets[day_key] = {
                "date": day_key,
                "total": 0,
                "defective": 0,
                "ml_predicted_defective": 0,
                "prob_sum": 0.0,
            }
        b = buckets[day_key]
        b["total"] += 1
        if is_def:
            b["defective"] += 1
        if pred_def:
            b["ml_predicted_defective"] += 1
        if prob is not None:
            b["prob_sum"] += float(prob)

    series = []
    for day_key in sorted(buckets.keys()):
        b = buckets[day_key]
        tot = b["total"]
        series.append(
            {
                "date": day_key,
                "total": tot,
                "defective": b["defective"],
                "failure_rate_pct": round(100.0 * b["defective"] / tot, 2) if tot else 0.0,
                "ml_predicted_defective": b["ml_predicted_defective"],
                "avg_risk_pct": round(100.0 * b["prob_sum"] / tot, 2) if tot else 0.0,
            }
        )
    return series


def get_anomalies_breakdown(
    db: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status: str | None = None,
    min_risk: float | None = None,
) -> dict[str, Any]:
    q_anom = (
        db.query(
            QualityInspection.anomaly_type,
            QualityInspection.severity,
            func.count(QualityInspection.id).label("cnt"),
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
        .filter(QualityInspection.anomaly_type != "NONE")
    )
    q_anom = _apply_common_filters(
        q_anom,
        start_date=start_date,
        end_date=end_date,
        category=category,
        line_code=line_code,
        status=status,
        min_risk=min_risk,
    )
    anom_rows = (
        q_anom.group_by(QualityInspection.anomaly_type, QualityInspection.severity)
        .order_by(func.count(QualityInspection.id).desc())
        .all()
    )

    by_type: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    for atype, sev, cnt in anom_rows:
        by_type[atype] = by_type.get(atype, 0) + int(cnt)
        by_severity[sev] = by_severity.get(sev, 0) + int(cnt)

    # Répartition par catégorie
    q_cat = (
        db.query(
            Product.category,
            func.count(QualityInspection.id).label("total"),
            func.sum(case((QualityInspection.is_defective.is_(True), 1), else_=0)).label("defective"),
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
    )
    q_cat = _apply_common_filters(
        q_cat,
        start_date=start_date,
        end_date=end_date,
        category=category,
        line_code=line_code,
        status=status,
        min_risk=min_risk,
    )
    cat_rows = q_cat.group_by(Product.category).all()
    by_category = [
        {
            "category": cat,
            "total": int(tot or 0),
            "defective": int(def_cnt or 0),
            "failure_rate_pct": round(100.0 * int(def_cnt or 0) / int(tot or 1), 2),
        }
        for cat, tot, def_cnt in cat_rows
    ]
    by_category.sort(key=lambda x: x["failure_rate_pct"], reverse=True)

    return {
        "by_anomaly_type": [
            {"anomaly_type": k, "count": v}
            for k, v in sorted(by_type.items(), key=lambda kv: kv[1], reverse=True)
        ],
        "by_severity": [{"severity": k, "count": v} for k, v in by_severity.items()],
        "by_category": by_category,
    }


def list_inspections_paginated(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    category: str | None = None,
    line_code: str | None = None,
    status: str | None = None,
    min_risk: float | None = None,
    predicted_only: bool = False,
    search: str | None = None,
) -> dict[str, Any]:
    q = (
        db.query(QualityInspection, Product, ProductionLine, MLPrediction)
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .outerjoin(MLPrediction, MLPrediction.inspection_id == QualityInspection.id)
    )
    q = _apply_common_filters(
        q,
        start_date=start_date,
        end_date=end_date,
        category=category,
        line_code=line_code,
        status=status,
        min_risk=min_risk,
        search=search,
    )
    if predicted_only:
        q = q.filter(MLPrediction.predicted_defective.is_(True))

    total = q.count()
    items_rows = (
        q.order_by(QualityInspection.inspected_at.desc(), QualityInspection.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = []
    for insp, prod, line, pred in items_rows:
        items.append(
            {
                "inspection_id": insp.id,
                "product_id": prod.id,
                "sku": prod.sku,
                "product_name": prod.product_name,
                "category": prod.category,
                "line_code": line.line_code,
                "inspected_at": insp.inspected_at.isoformat(),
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
                "status": insp.status,
                "is_defective": insp.is_defective,
                "anomaly_type": insp.anomaly_type,
                "severity": insp.severity,
                "failure_probability": pred.failure_probability if pred else None,
                "predicted_defective": pred.predicted_defective if pred else None,
                "risk_level": pred.risk_level if pred else None,
            }
        )

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "items": items,
    }


def get_filter_options(db: Session) -> dict[str, Any]:
    categories = [r[0] for r in db.query(Product.category).distinct().order_by(Product.category).all()]
    lines = [
        {"line_code": r.line_code, "line_name": r.line_name}
        for r in db.query(ProductionLine).order_by(ProductionLine.line_code).all()
    ]
    products = [
        {"sku": r.sku, "product_name": r.product_name, "category": r.category}
        for r in db.query(Product).order_by(Product.sku).all()
    ]
    return {"categories": categories, "lines": lines, "products": products}
