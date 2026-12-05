from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from ai_engine.explainability.shap_service import get_shap_service
from ai_engine.llm.provider import get_llm_provider, synthesize_grounded_response
from ai_engine.ml.pipeline import MLService
from app.core.config import get_settings
from app.services.alerts_service import list_alerts
from app.services.analytics_service import get_anomalies_breakdown, get_kpis


def _build_category_chart_png(by_category: list[dict[str, Any]]) -> io.BytesIO:
    buf = io.BytesIO()
    fig, ax = plt.subplots(figsize=(6.4, 2.8), dpi=130)
    cats = [c["category"] for c in by_category]
    rates = [c["failure_rate_pct"] for c in by_category]
    bars = ax.barh(cats, rates, color="#2563eb")
    ax.set_xlabel("Taux de défaillance confirmé (%)")
    ax.set_title("Taux de défaillance par catégorie (Données Demo synthétiques)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, rates):
        ax.text(val + 0.4, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8)
    plt.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def _build_shap_chart_png(shap_features: list[dict[str, Any]]) -> io.BytesIO:
    buf = io.BytesIO()
    top = shap_features[:7][::-1]
    fig, ax = plt.subplots(figsize=(6.4, 2.8), dpi=130)
    names = [f["feature"] for f in top]
    vals = [f["mean_abs_shap"] for f in top]
    ax.barh(names, vals, color="#0d9488")
    ax.set_xlabel("Importance moyenne |SHAP|")
    ax.set_title("Top variables influentes du modèle ML Demo (SHAP global)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_quality_report_pdf(
    db: Session,
    title: str = "Rapport Qualité & Maintenance Prédictive — Watts AI Copilot (Demo)",
    category: str | None = None,
    line_code: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    out_dir = Path(settings.REPORTS_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    kpis = get_kpis(db, category=category, line_code=line_code)
    breakdown = get_anomalies_breakdown(db, category=category, line_code=line_code)
    alerts = list_alerts(db)[:6]

    ml_service = MLService()
    ml_metrics = ml_service.get_metrics() if ml_service.is_ready() else {}
    shap_global = get_shap_service().explain_global(top_n=7) if ml_service.is_ready() else {"features": []}

    factual_summary = (
        f"Sur l'échantillon synthétique Demo analysé ({kpis['total_inspections']} inspections sur "
        f"{kpis['distinct_products']} produits distincts), {kpis['conforming_count']} pièces sont conformes et "
        f"{kpis['defective_count']} sont défaillantes, soit un taux de défaillance de {kpis['failure_rate_pct']}%. "
        f"Le modèle ML Demo estime un risque positif sur {kpis['ml_positive_rate_pct']}% des inspections "
        f"et {kpis['active_alerts_count']} alertes actives sont recensées."
    )
    provider = get_llm_provider(settings)
    synthesis_text, llm_mode = synthesize_grounded_response(
        provider,
        "Rédige une synthèse exécutive concise de ces résultats qualité.",
        factual_summary,
    )

    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"watts_demo_report_{stamp}.pdf"
    pdf_path = out_dir / filename

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, rightMargin=1.5 * cm, leftMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    elements: list[Any] = []

    elements.append(Paragraph(title, styles["Title"]))
    elements.append(
        Paragraph(
            f"Généré le {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Mode : {settings.APP_MODE.upper()} "
            f"(Données 100% synthétiques, seed={settings.DEMO_SEED}) | Synthèse IA : {llm_mode}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("1. Synthèse exécutive (basée sur calculs vérifiés)", styles["Heading2"]))
    elements.append(Paragraph(synthesis_text, styles["Normal"]))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("2. Indicateurs Qualité & Prédictifs (KPI)", styles["Heading2"]))
    kpi_table_data = [
        ["Indicateur", "Valeur calculée"],
        ["Inspections analysées", str(kpis["total_inspections"])],
        ["Produits conformes", str(kpis["conforming_count"])],
        ["Produits défaillants", str(kpis["defective_count"])],
        ["Taux de défaillance confirmé", f"{kpis['failure_rate_pct']} %"],
        ["Prédictions ML positives", f"{kpis['ml_predicted_defective_count']} ({kpis['ml_positive_rate_pct']} %)"],
        ["Température moyenne", f"{kpis['avg_temperature_c']} °C"],
        ["Score qualité soudure moyen", f"{kpis['avg_solder_quality']} / 100"],
        ["Alertes actives non acquittées", str(kpis["active_alerts_count"])],
    ]
    tbl = Table(kpi_table_data, colWidths=[9.5 * cm, 6.5 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]
        )
    )
    elements.append(tbl)
    elements.append(Spacer(1, 12))

    if breakdown["by_category"]:
        elements.append(Paragraph("3. Répartition des défaillances par catégorie", styles["Heading2"]))
        chart1 = _build_category_chart_png(breakdown["by_category"])
        elements.append(Image(chart1, width=16 * cm, height=7 * cm))
        elements.append(Spacer(1, 10))

    if ml_metrics:
        elements.append(Paragraph("4. Modèle ML Demo & Explicabilité SHAP", styles["Heading2"]))
        elements.append(
            Paragraph(
                f"Modèle {ml_metrics.get('model_version')} — ROC-AUC test : {ml_metrics.get('roc_auc')} | "
                f"F1 : {ml_metrics.get('f1_score')} | Accuracy : {ml_metrics.get('accuracy')}. "
                f"({ml_metrics.get('disclaimer')})",
                styles["Normal"],
            )
        )
        if shap_global.get("features"):
            chart2 = _build_shap_chart_png(shap_global["features"])
            elements.append(Image(chart2, width=16 * cm, height=7 * cm))
        elements.append(Spacer(1, 10))

    elements.append(Paragraph("5. Alertes intelligentes récentes", styles["Heading2"]))
    if alerts:
        for a in alerts:
            elements.append(
                Paragraph(
                    f"<b>[{a['severity']}] {a['title']}</b> ({a['alert_type']}) — {a['description']}",
                    styles["Normal"],
                )
            )
    else:
        elements.append(Paragraph("Aucune alerte active enregistrée.", styles["Normal"]))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("6. Sources et Limites de l'analyse", styles["Heading2"]))
    elements.append(
        Paragraph(
            "Sources : Base de données synthétique Demo (seed fixe), service analytique SQL, modèle XGBoost Demo et "
            "explications SHAP TreeExplainer. Limites : toutes les données sont fictives ; les explications SHAP "
            "et prédictions ne constituent pas une preuve de causalité physique.",
            styles["Normal"],
        )
    )

    doc.build(elements)
    return {
        "filename": filename,
        "path": str(pdf_path),
        "size_bytes": pdf_path.stat().st_size,
        "llm_mode": llm_mode,
    }
