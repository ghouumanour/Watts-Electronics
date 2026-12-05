from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd
import shap

from ai_engine.ml.pipeline import ALL_FEATURES, CATEGORICAL_FEATURES, MLService, NUMERIC_FEATURES


class ShapService:
    """Explainable AI service powered by shap.TreeExplainer on the Demo XGBoost pipeline."""

    def __init__(self, ml_service: MLService | None = None) -> None:
        self.ml_service = ml_service or MLService()
        self._explainer: shap.TreeExplainer | None = None

    def _get_components(self) -> tuple[Any, Any, shap.TreeExplainer, list[str]]:
        pipeline, _ = self.ml_service.load()
        preprocessor = pipeline.named_steps["preprocessor"]
        classifier = pipeline.named_steps["classifier"]
        if self._explainer is None:
            self._explainer = shap.TreeExplainer(classifier)
        feature_names = list(preprocessor.get_feature_names_out())
        return preprocessor, classifier, self._explainer, feature_names

    @staticmethod
    def _parent_feature(encoded_name: str) -> str:
        # num__temperature_c -> temperature_c ; cat__category_Power Modules -> category
        clean = encoded_name.split("__", 1)[-1]
        if clean in NUMERIC_FEATURES:
            return clean
        for cat in CATEGORICAL_FEATURES:
            if clean.startswith(f"{cat}_"):
                return cat
        return clean

    def _aggregate_shap_vector(
        self, shap_row: np.ndarray, encoded_names: list[str], raw_row: dict[str, Any]
    ) -> list[dict[str, Any]]:
        grouped: dict[str, float] = {f: 0.0 for f in ALL_FEATURES}
        for idx, enc_name in enumerate(encoded_names):
            parent = self._parent_feature(enc_name)
            grouped[parent] = grouped.get(parent, 0.0) + float(shap_row[idx])

        contributions = []
        for feat, val in grouped.items():
            contributions.append(
                {
                    "feature": feat,
                    "feature_value": raw_row.get(feat),
                    "shap_value": round(float(val), 5),
                    "abs_shap": round(abs(float(val)), 5),
                    "direction": "increases_risk" if val >= 0 else "decreases_risk",
                }
            )
        contributions.sort(key=lambda item: item["abs_shap"], reverse=True)
        return contributions

    def explain_local(
        self, record: dict[str, Any], threshold: float | None = None
    ) -> dict[str, Any]:
        pred = self.ml_service.predict_one(record, threshold=threshold)
        df = self.ml_service._validate_and_frame([record])
        preprocessor, _, explainer, enc_names = self._get_components()

        X_trans = preprocessor.transform(df)
        shap_vals = explainer.shap_values(X_trans)
        if isinstance(shap_vals, list):
            shap_row = np.asarray(shap_vals[-1])[0]
            base_val = float(np.asarray(explainer.expected_value)[-1])
        else:
            shap_row = np.asarray(shap_vals)[0]
            exp = explainer.expected_value
            base_val = float(exp[0] if isinstance(exp, (list, np.ndarray)) else exp)

        contributions = self._aggregate_shap_vector(shap_row, enc_names, df.iloc[0].to_dict())
        top_pos = [c for c in contributions if c["shap_value"] > 0][:3]
        top_neg = [c for c in contributions if c["shap_value"] < 0][:2]

        pos_txt = ", ".join(f"{c['feature']}={c['feature_value']} (+{c['shap_value']:.3f})" for c in top_pos)
        neg_txt = ", ".join(f"{c['feature']}={c['feature_value']} ({c['shap_value']:.3f})" for c in top_neg)

        summary = (
            f"Le modèle Demo estime une probabilité de défaillance de {pred['failure_probability']*100:.1f}% "
            f"(niveau {pred['risk_level']}). "
        )
        if pos_txt:
            summary += f"Facteurs augmentant le score de risque : {pos_txt}. "
        if neg_txt:
            summary += f"Facteurs atténuant le score : {neg_txt}. "
        summary += (
            "Limite XAI : ces contributions SHAP mesurent l'influence statistique dans le modèle appris "
            "et ne constituent pas une preuve de causalité physique."
        )

        return {
            "prediction": pred,
            "base_value_log_odds": round(base_val, 5),
            "shap_sum_log_odds": round(float(np.sum(shap_row)), 5),
            "contributions": contributions,
            "natural_language_explanation": summary,
            "causality_disclaimer": "SHAP reflète la contribution aux prédictions du modèle Demo et non une causalité physique.",
        }

    def explain_global(self, top_n: int = 10) -> dict[str, Any]:
        sample_path = self.ml_service.model_dir / "shap_sample.json"
        if not sample_path.exists():
            raise FileNotFoundError("Échantillon SHAP introuvable. Entraînez d'abord le modèle Demo.")
        df = pd.read_json(sample_path)
        preprocessor, _, explainer, enc_names = self._get_components()
        X_trans = preprocessor.transform(df[ALL_FEATURES])
        shap_vals = explainer.shap_values(X_trans)
        if isinstance(shap_vals, list):
            mat = np.asarray(shap_vals[-1])
        else:
            mat = np.asarray(shap_vals)

        parent_totals: dict[str, np.ndarray] = {f: np.zeros(mat.shape[0]) for f in ALL_FEATURES}
        for idx, enc_name in enumerate(enc_names):
            parent = self._parent_feature(enc_name)
            parent_totals[parent] = parent_totals[parent] + mat[:, idx]

        ranking = []
        for feat, vec in parent_totals.items():
            mean_abs = float(np.mean(np.abs(vec)))
            mean_signed = float(np.mean(vec))
            ranking.append(
                {
                    "feature": feat,
                    "mean_abs_shap": round(mean_abs, 5),
                    "mean_signed_shap": round(mean_signed, 5),
                }
            )
        ranking.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
        return {
            "sample_size": int(len(df)),
            "features": ranking[:top_n],
            "causality_disclaimer": "Importance globale SHAP calculée sur données synthétiques Demo (non causale).",
        }


@lru_cache(maxsize=1)
def get_shap_service() -> ShapService:
    return ShapService()
