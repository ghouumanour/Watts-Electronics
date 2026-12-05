from __future__ import annotations

import math
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sqlalchemy import text

# Permet d'exécuter `python demo/seed.py` depuis la racine du projet ou `demo/`
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.auth import hash_password
from app.core.config import get_settings
from app.core.security_guard import validate_fail_closed
from app.db.models import (
    Base,
    Batch,
    ProductionLine,
    Product,
    QualityInspection,
    User,
)
from app.db.session import get_engine, get_session_factory


LINES_DATA = [
    ("LINE-A", "Ligne CMS Alpha", "Zone Nord", 450),
    ("LINE-B", "Ligne Assemblage Puissance", "Zone Est", 320),
    ("LINE-C", "Ligne Capteurs & IoT", "Zone Sud", 500),
    ("LINE-D", "Ligne Tests & Relais", "Zone Ouest", 280),
]

PRODUCTS_CATALOG = [
    ("WE-DEMO-001", "Module Puissance PM-120", "Power Modules", 84.50, 42.0, 1),
    ("WE-DEMO-002", "Module Puissance PM-240", "Power Modules", 112.00, 48.0, 1),
    ("WE-DEMO-003", "Convertisseur DC-DC 48V", "Power Modules", 95.30, 45.0, 1),
    ("WE-DEMO-004", "Onduleur Compact IC-80", "Power Modules", 145.00, 52.0, 1),
    ("WE-DEMO-005", "Capteur Thermique PT-X1", "Smart Sensors", 32.40, 24.0, 2),
    ("WE-DEMO-006", "Capteur Vibration VB-200", "Smart Sensors", 49.90, 28.0, 2),
    ("WE-DEMO-007", "Capteur Courant Hall-50A", "Smart Sensors", 38.20, 26.0, 2),
    ("WE-DEMO-008", "Sonde Pression Diff-P4", "Smart Sensors", 54.00, 30.0, 2),
    ("WE-DEMO-009", "Variateur Moteur VM-500", "Motor Controllers", 168.00, 55.0, 0),
    ("WE-DEMO-010", "Contrôleur Brushless CB-30", "Motor Controllers", 129.50, 46.0, 0),
    ("WE-DEMO-011", "Carte Commande Axe-Z2", "Motor Controllers", 142.00, 50.0, 1),
    ("WE-DEMO-012", "Driver Pas-à-Pas DP-12", "Motor Controllers", 67.80, 34.0, 0),
    ("WE-DEMO-013", "Passerelle IoT Edge-G1", "IoT Gateways", 118.00, 38.0, 2),
    ("WE-DEMO-014", "Module Télémétrie LoRa-X", "IoT Gateways", 74.50, 32.0, 2),
    ("WE-DEMO-015", "Passerelle Modbus ETH-M2", "IoT Gateways", 89.00, 36.0, 0),
    ("WE-DEMO-016", "Concentrateur MQTT-Pro", "IoT Gateways", 104.00, 40.0, 2),
    ("WE-DEMO-017", "Relais Sécurité Dual-SR2", "Safety Relays", 61.20, 29.0, 3),
    ("WE-DEMO-018", "Relais Arrêt Urgence AU-4", "Safety Relays", 58.90, 27.0, 3),
    ("WE-DEMO-019", "Module Surveillance Isolement", "Safety Relays", 92.00, 35.0, 3),
    ("WE-DEMO-020", "Relais Temporisé RT-90", "Safety Relays", 44.50, 25.0, 3),
]


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


def _classify_anomaly(
    is_defective: bool,
    temperature_c: float,
    vibration_mms: float,
    voltage_v: float,
    solder_quality_score: float,
    cycle_time_sec: float,
    target_cycle: float,
) -> tuple[str, str]:
    if not is_defective:
        if temperature_c > 74.0 or vibration_mms > 4.2:
            return "THERMAL_DRIFT" if temperature_c > 74.0 else "VIBRATION_SPIKE", "LOW"
        return "NONE", "NONE"

    deviations = {
        "THERMAL_DRIFT": max(0.0, (temperature_c - 72.0) / 10.0),
        "VIBRATION_SPIKE": max(0.0, (vibration_mms - 3.6) / 1.5),
        "VOLTAGE_INSTABILITY": abs(voltage_v - 230.0) / 8.0,
        "SOLDER_DEFECT": max(0.0, (74.0 - solder_quality_score) / 14.0),
        "CYCLE_OVERLOAD": max(0.0, (cycle_time_sec - target_cycle * 1.15) / 10.0),
    }
    anomaly_type = max(deviations, key=deviations.get)
    score = deviations[anomaly_type]
    if score >= 1.5:
        severity = "CRITICAL"
    elif score >= 0.9:
        severity = "HIGH"
    else:
        severity = "MEDIUM"
    return anomaly_type, severity


def seed_database(reset: bool = False) -> dict[str, int]:
    settings = get_settings()
    validate_fail_closed(settings)

    engine = get_engine()
    if settings.DATABASE_URL.startswith("postgresql"):
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))

    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    SessionLocal = get_session_factory()
    rng = np.random.default_rng(settings.DEMO_SEED)
    py_rng = random.Random(settings.DEMO_SEED)

    now = datetime(2026, 12, 5, 12, 0, 0)

    with SessionLocal() as db:
        existing_lines = db.query(ProductionLine).count()
        if existing_lines > 0 and not reset:
            return {
                "users": db.query(User).count(),
                "lines": existing_lines,
                "products": db.query(Product).count(),
                "batches": db.query(Batch).count(),
                "inspections": db.query(QualityInspection).count(),
            }

        # 1. Seed Demo Users
        users_spec = [
            (settings.DEMO_ADMIN_EMAIL, "Administrateur Demo", settings.DEMO_ADMIN_PASSWORD, "admin"),
            ("analyst@watts-demo.local", "Analyste Qualité Demo", settings.DEMO_USER_PASSWORD, "analyst"),
            (settings.DEMO_USER_EMAIL, "Professeur Jury (Demo)", settings.DEMO_USER_PASSWORD, "demo_viewer"),
        ]
        for email, full_name, password, role in users_spec:
            if not db.query(User).filter(User.email == email).first():
                db.add(
                    User(
                        email=email,
                        full_name=full_name,
                        password_hash=hash_password(password),
                        role=role,
                        is_active=True,
                    )
                )
        db.flush()

        # 2. Seed Production Lines
        lines: list[ProductionLine] = []
        for code, name, zone, cap in LINES_DATA:
            line = ProductionLine(line_code=code, line_name=name, facility_zone=zone, shift_capacity=cap)
            db.add(line)
            lines.append(line)
        db.flush()

        # 3. Seed Products
        products: list[Product] = []
        for sku, pname, cat, cost, target_ct, line_idx in PRODUCTS_CATALOG:
            prod = Product(
                sku=sku,
                product_name=pname,
                category=cat,
                unit_cost_eur=cost,
                target_cycle_time_sec=target_ct,
                line_id=lines[line_idx].id,
            )
            db.add(prod)
            products.append(prod)
        db.flush()

        # 4. Seed 60 Batches over last 90 days
        shifts = ["Morning", "Afternoon", "Night"]
        teams = ["Equipe-A", "Equipe-B", "Equipe-C", "Equipe-D"]
        batches: list[Batch] = []
        for b_idx in range(60):
            days_ago = int(89 - (b_idx * 89 / 59))
            produced_at = now - timedelta(days=days_ago, hours=py_rng.randint(1, 20))
            line = lines[b_idx % len(lines)]
            batch = Batch(
                batch_code=f"LOT-2026-{b_idx + 1:03d}",
                line_id=line.id,
                shift=shifts[b_idx % len(shifts)],
                operator_team=teams[b_idx % len(teams)],
                units_produced=int(rng.integers(80, 260)),
                produced_at=produced_at,
            )
            db.add(batch)
            batches.append(batch)
        db.flush()

        # 5. Seed 1,200 Quality Inspections with realistic non-linear physics
        inspections: list[QualityInspection] = []
        for i in range(1200):
            batch = batches[i % len(batches)]
            line_products = [p for p in products if p.line_id == batch.line_id]
            product = py_rng.choice(line_products)
            line_code = lines[next(idx for idx, ln in enumerate(lines) if ln.id == batch.line_id)].line_code

            days_from_now = (now - batch.produced_at).total_seconds() / 86400.0
            recent_drift = 1.0 if (days_from_now <= 14.0 and line_code == "LINE-B") else 0.0
            power_bias = 0.55 if product.category == "Power Modules" else 0.0

            temp = float(np.clip(rng.normal(61.5 + 8.5 * recent_drift + 4.0 * power_bias, 7.5), 40.0, 98.0))
            vibration = float(np.clip(rng.normal(2.4 + 1.3 * recent_drift, 1.05), 0.3, 8.8))
            voltage = float(np.clip(rng.normal(230.0, 5.2 + 2.5 * recent_drift), 205.0, 255.0))
            current = float(np.clip(rng.normal(7.5 + 3.5 * power_bias, 2.2), 1.0, 20.0))
            humidity = float(np.clip(rng.normal(46.0, 11.0), 18.0, 88.0))
            cycle_time = float(
                np.clip(
                    product.target_cycle_time_sec + rng.normal(1.5 + 3.0 * recent_drift, 4.2),
                    15.0,
                    90.0,
                )
            )
            solder = float(np.clip(rng.normal(84.0 - 9.0 * recent_drift, 8.5), 35.0, 100.0))
            noise = float(np.clip(62.0 + 2.8 * vibration + rng.normal(0.0, 3.0), 50.0, 95.0))
            op_hours = float(np.clip(rng.gamma(3.0, 320.0), 20.0, 4500.0))
            maint_age = int(np.clip(rng.integers(1, 68) + (12 if recent_drift else 0), 0, 90))

            logit = (
                -3.65
                + 0.24 * max(0.0, temp - 64.0)
                + 1.05 * max(0.0, vibration - 2.9)
                + 0.14 * max(0.0, 77.0 - solder)
                + 0.20 * max(0.0, abs(voltage - 230.0) - 5.5)
                + 0.05 * max(0.0, maint_age - 30)
                + 0.10 * max(0.0, cycle_time - product.target_cycle_time_sec * 1.08)
                + 0.0003 * op_hours
                + 0.50 * power_bias
                + float(rng.normal(0.0, 0.25))
            )
            prob_true = _sigmoid(logit)
            is_defective = bool(rng.random() < prob_true)
            status = "DEFAILLANT" if is_defective else "CONFORME"
            anomaly_type, severity = _classify_anomaly(
                is_defective, temp, vibration, voltage, solder, cycle_time, product.target_cycle_time_sec
            )

            inspected_at = batch.produced_at + timedelta(minutes=py_rng.randint(10, 420))
            inspections.append(
                QualityInspection(
                    product_id=product.id,
                    batch_id=batch.id,
                    inspected_at=inspected_at,
                    temperature_c=round(temp, 2),
                    vibration_mms=round(vibration, 2),
                    voltage_v=round(voltage, 2),
                    current_a=round(current, 2),
                    humidity_pct=round(humidity, 2),
                    cycle_time_sec=round(cycle_time, 2),
                    solder_quality_score=round(solder, 2),
                    ambient_noise_db=round(noise, 2),
                    operating_hours=round(op_hours, 1),
                    maintenance_age_days=maint_age,
                    status=status,
                    is_defective=is_defective,
                    anomaly_type=anomaly_type,
                    severity=severity,
                )
            )

        db.add_all(inspections)
        db.commit()

        return {
            "users": db.query(User).count(),
            "lines": db.query(ProductionLine).count(),
            "products": db.query(Product).count(),
            "batches": db.query(Batch).count(),
            "inspections": db.query(QualityInspection).count(),
        }


if __name__ == "__main__":
    reset_flag = "--reset" in sys.argv
    counts = seed_database(reset=reset_flag)
    print(f"[DEMO SEED OK] {counts}")
