from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sqlalchemy.orm import Session
from xgboost import XGBClassifier

from app.core.config import get_settings
from app.db.models import MLPrediction, Product, ProductionLine, QualityInspection

NUMERIC_FEATURES = [
    "temperature_c",
    "vibration_mms",
    "voltage_v",
    "current_a",
    "humidity_pct",
    "cycle_time_sec",
    "solder_quality_score",
    "ambient_noise_db",
    "operating_hours",
    "maintenance_age_days",
]
CATEGORICAL_FEATURES = ["category", "line_code"]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

MODEL_VERSION = "xgb-demo-v1.0"


def risk_level_from_probability(prob: float) -> str:
    if prob >= 0.80:
        return "CRITICAL"
    if prob >= 0.60:
        return "HIGH"
    if prob >= 0.35:
        return "MEDIUM"
    return "LOW"


def _load_training_dataframe(db: Session) -> pd.DataFrame:
    rows = (
        db.query(
            QualityInspection.id.label("inspection_id"),
            QualityInspection.product_id,
            QualityInspection.temperature_c,
            QualityInspection.vibration_mms,
            QualityInspection.voltage_v,
            QualityInspection.current_a,
            QualityInspection.humidity_pct,
            QualityInspection.cycle_time_sec,
            QualityInspection.solder_quality_score,
            QualityInspection.ambient_noise_db,
            QualityInspection.operating_hours,
            QualityInspection.maintenance_age_days,
            QualityInspection.is_defective,
            Product.category,
            ProductionLine.line_code,
        )
        .join(Product, QualityInspection.product_id == Product.id)
        .join(ProductionLine, Product.line_id == ProductionLine.id)
        .all()
    )
    if not rows:
        raise RuntimeError("Aucune inspection disponible en base pour entraîner le modèle Demo.")
    df = pd.DataFrame([dict(r._mapping) for r in rows])
    df["is_defective"] = df["is_defective"].astype(int)
    return df


def train_demo_model(db: Session, model_dir: str | Path | None = None) -> dict[str, Any]:
    settings = get_settings()
    target_dir = Path(model_dir or settings.ML_MODEL_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    df = _load_training_dataframe(db)
    X = df[ALL_FEATURES].copy()
    y = df["is_defective"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=settings.DEMO_SEED
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                NUMERIC_FEATURES,
            ),
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    pos_count = int(y_train.sum())
    neg_count = int(len(y_train) - pos_count)
    scale_pos = round(neg_count / max(pos_count, 1), 3)

    clf = XGBClassifier(
        n_estimators=110,
        max_depth=3,
        learning_rate=0.05,
        min_child_weight=5,
        reg_lambda=2.0,
        subsample=0.85,
        colsample_bytree=0.85,
        scale_pos_weight=min(scale_pos, 1.8),
        random_state=settings.DEMO_SEED,
        eval_metric="logloss",
        n_jobs=1,
    )

    pipeline = Pipeline([("preprocessor", preprocessor), ("classifier", clf)])
    pipeline.fit(X_train, y_train)

    y_prob = pipeline.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= settings.ML_THRESHOLD).astype(int)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=settings.DEMO_SEED)
    cv_auc = cross_val_score(pipeline, X, y, cv=cv, scoring="roc_auc", n_jobs=1)

    cm = confusion_matrix(y_test, y_pred).tolist()
    metrics = {
        "model_version": MODEL_VERSION,
        "is_demo_model": True,
        "disclaimer": "Modèle de démonstration entraîné exclusivement sur données synthétiques.",
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "positive_rate_dataset": round(float(y.mean()), 4),
        "threshold_default": float(settings.ML_THRESHOLD),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "cv_roc_auc_mean": round(float(cv_auc.mean()), 4),
        "cv_roc_auc_std": round(float(cv_auc.std()), 4),
        "confusion_matrix": cm,
        "features": ALL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
    }

    joblib.dump(pipeline, target_dir / "model_pipeline.joblib")
    (target_dir / "model_metadata.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Stocke un échantillon représentatif (max 150 lignes) pour calcul SHAP global rapide
    sample_df = X_train.sample(n=min(150, len(X_train)), random_state=settings.DEMO_SEED)
    sample_df.to_json(target_dir / "shap_sample.json", orient="records")

    # Met à jour la table ml_predictions pour toutes les inspections
    all_probs = pipeline.predict_proba(X)[:, 1]
    db.query(MLPrediction).delete()
    db.flush()

    preds = []
    for idx, row in df.iterrows():
        prob = float(all_probs[idx])
        pred_flag = prob >= settings.ML_THRESHOLD
        preds.append(
            MLPrediction(
                inspection_id=int(row["inspection_id"]),
                product_id=int(row["product_id"]),
                model_version=MODEL_VERSION,
                failure_probability=round(prob, 4),
                predicted_defective=bool(pred_flag),
                threshold_used=float(settings.ML_THRESHOLD),
                risk_level=risk_level_from_probability(prob),
                predicted_at=datetime.utcnow(),
            )
        )
    db.add_all(preds)
    db.commit()
    return metrics


class MLService:
    """Service d'inférence ML garantissant l'ordre, la présence et les types des variables."""

    def __init__(self, model_dir: str | Path | None = None) -> None:
        settings = get_settings()
        self.model_dir = Path(model_dir or settings.ML_MODEL_DIR)
        self._pipeline: Pipeline | None = None
        self._metadata: dict[str, Any] | None = None

    def is_ready(self) -> bool:
        return (self.model_dir / "model_pipeline.joblib").exists()

    def load(self) -> tuple[Pipeline, dict[str, Any]]:
        model_path = self.model_dir / "model_pipeline.joblib"
        meta_path = self.model_dir / "model_metadata.json"
        if not model_path.exists():
            raise FileNotFoundError(
                f"Artefact modèle introuvable dans {model_path}. Exécutez l'entraînement Demo d'abord."
            )
        if self._pipeline is None:
            self._pipeline = joblib.load(model_path)
        if self._metadata is None and meta_path.exists():
            self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        return self._pipeline, (self._metadata or {})

    def clear_cache(self) -> None:
        self._pipeline = None
        self._metadata = None

    def get_metrics(self) -> dict[str, Any]:
        _, meta = self.load()
        return meta

    def _validate_and_frame(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        if not records:
            raise ValueError("La liste d'entrées pour la prédiction est vide.")
        rows = []
        for idx, rec in enumerate(records):
            missing = [f for f in ALL_FEATURES if f not in rec or rec[f] is None]
            if missing:
                raise ValueError(f"Enregistrement #{idx}: colonnes manquantes {missing}")
            ordered: dict[str, Any] = {}
            for col in NUMERIC_FEATURES:
                try:
                    ordered[col] = float(rec[col])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Enregistrement #{idx}: '{col}' doit être numérique.") from exc
            for col in CATEGORICAL_FEATURES:
                ordered[col] = str(rec[col])
            rows.append(ordered)
        return pd.DataFrame(rows, columns=ALL_FEATURES)

    def predict_batch(
        self, records: list[dict[str, Any]], threshold: float | None = None
    ) -> list[dict[str, Any]]:
        settings = get_settings()
        th = float(threshold if threshold is not None else settings.ML_THRESHOLD)
        pipeline, meta = self.load()
        df = self._validate_and_frame(records)
        probs = pipeline.predict_proba(df)[:, 1]
        version = meta.get("model_version", MODEL_VERSION)
        results = []
        for prob in probs:
            p = round(float(prob), 4)
            results.append(
                {
                    "failure_probability": p,
                    "predicted_defective": bool(p >= th),
                    "risk_level": risk_level_from_probability(p),
                    "threshold_used": th,
                    "model_version": version,
                    "is_demo_model": True,
                }
            )
        return results

    def predict_one(self, record: dict[str, Any], threshold: float | None = None) -> dict[str, Any]:
        return self.predict_batch([record], threshold=threshold)[0]
