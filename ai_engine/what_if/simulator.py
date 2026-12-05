from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ai_engine.ml.pipeline import MLService, NUMERIC_FEATURES
from app.db.models import Product, ProductionLine, QualityInspection

FEATURE_BOUNDS: dict[str, tuple[float, float]] = {
    "temperature_c": (20.0, 120.0),
    "vibration_mms": (0.1, 15.0),
    "voltage_v": (180.0, 270.0),
    "current_a": (0.5, 30.0),
    "humidity_pct": (5.0, 99.0),
    "cycle_time_sec": (10.0, 150.0),
    "solder_quality_score": (0.0, 100.0),
    "ambient_noise_db": (30.0, 120.0),
    "operating_hours": (0.0, 10000.0),
    "maintenance_age_days": (0.0, 365.0),
}


class WhatIfSimulator:
    """In-memory What-if simulation service (never writes or modifies database rows)."""

    def __init__(self, ml_service: MLService | None = None) -> None:
        self.ml_service = ml_service or MLService()

    def simulate_from_inspection(
        self,
        db: Session,
        inspection_id: int | None = None,
        product_sku: str | None = None,
        absolute_overrides: dict[str, float] | None = None,
        percent_changes: dict[str, float] | None = None,
        threshold: float | None = None,
    ) -> dict[str, Any]:
        query = (
            db.query(QualityInspection, Product, ProductionLine)
            .join(Product, QualityInspection.product_id == Product.id)
            .join(ProductionLine, Product.line_id == ProductionLine.id)
        )
        if inspection_id is not None:
            row = query.filter(QualityInspection.id == inspection_id).first()
        elif product_sku is not None:
            row = (
                query.filter(Product.sku == product_sku)
                .order_by(QualityInspection.inspected_at.desc())
                .first()
            )
        else:
            row = query.order_by(QualityInspection.is_defective.desc(), QualityInspection.inspected_at.desc()).first()

        if not row:
            raise ValueError("Aucune inspection de référence trouvée pour la simulation What-if.")

        insp, prod, line = row
        baseline = {
            "temperature_c": insp.temperature_c,
            "vibration_mms": insp.vibration_mms,
            "voltage_v": insp.voltage_v,
            "current_a": insp.current_a,
            "humidity_pct": insp.humidity_pct,
            "cycle_time_sec": insp.cycle_time_sec,
            "solder_quality_score": insp.solder_quality_score,
            "ambient_noise_db": insp.ambient_noise_db,
            "operating_hours": insp.operating_hours,
            "maintenance_age_days": float(insp.maintenance_age_days),
            "category": prod.category,
            "line_code": line.line_code,
        }
        return self.simulate_vector(
            baseline=baseline,
            absolute_overrides=absolute_overrides,
            percent_changes=percent_changes,
            threshold=threshold,
            context_meta={
                "inspection_id": insp.id,
                "sku": prod.sku,
                "product_name": prod.product_name,
            },
        )

    def simulate_vector(
        self,
        baseline: dict[str, Any],
        absolute_overrides: dict[str, float] | None = None,
        percent_changes: dict[str, float] | None = None,
        threshold: float | None = None,
        context_meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        simulated = dict(baseline)
        applied_changes: list[dict[str, Any]] = []

        for var, pct in (percent_changes or {}).items():
            if var not in NUMERIC_FEATURES:
                raise ValueError(f"Variable non modifiable dans What-if : '{var}'")
            if pct < -90.0 or pct > 300.0:
                raise ValueError(f"Variation en pourcentage hors limites [-90%, +300%] pour '{var}'.")
            old_val = float(simulated[var])
            new_val = old_val * (1.0 + float(pct) / 100.0)
            low, high = FEATURE_BOUNDS[var]
            if not (low <= new_val <= high):
                raise ValueError(
                    f"Valeur simulée {new_val:.2f} hors limites autorisées [{low}, {high}] pour '{var}'."
                )
            simulated[var] = round(new_val, 3)
            applied_changes.append(
                {"variable": var, "old_value": old_val, "new_value": simulated[var], "change_pct": pct}
            )

        for var, val in (absolute_overrides or {}).items():
            if var not in NUMERIC_FEATURES:
                raise ValueError(f"Variable non modifiable dans What-if : '{var}'")
            low, high = FEATURE_BOUNDS[var]
            if not (low <= float(val) <= high):
                raise ValueError(f"Valeur {val} hors limites [{low}, {high}] pour '{var}'.")
            old_val = float(simulated[var])
            simulated[var] = round(float(val), 3)
            applied_changes.append(
                {"variable": var, "old_value": old_val, "new_value": simulated[var], "change_pct": None}
            )

        before_pred = self.ml_service.predict_one(baseline, threshold=threshold)
        after_pred = self.ml_service.predict_one(simulated, threshold=threshold)

        delta_prob = round(after_pred["failure_probability"] - before_pred["failure_probability"], 4)
        delta_pct_pts = round(delta_prob * 100.0, 2)

        direction = "augmente" if delta_prob > 0 else ("diminue" if delta_prob < 0 else "reste inchangée")
        interpretation = (
            f"Simulation en mémoire (aucune modification enregistrée en base) : la probabilité estimée "
            f"{direction} de {before_pred['failure_probability']*100:.1f}% ({before_pred['risk_level']}) "
            f"à {after_pred['failure_probability']*100:.1f}% ({after_pred['risk_level']}), "
            f"soit {delta_pct_pts:+.2f} points de pourcentage. "
            f"Note : cette simulation reflète la réaction du modèle ML Demo et ne prouve pas une causalité physique."
        )

        return {
            "context": context_meta or {},
            "baseline_features": baseline,
            "simulated_features": simulated,
            "applied_changes": applied_changes,
            "before": before_pred,
            "after": after_pred,
            "delta_probability": delta_prob,
            "delta_percentage_points": delta_pct_pts,
            "interpretation": interpretation,
            "database_modified": False,
        }
