from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=3, max_length=128)


class UserProfile(BaseModel):
    email: str
    full_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class MLFeaturesInput(BaseModel):
    temperature_c: float = Field(..., ge=-20.0, le=200.0)
    vibration_mms: float = Field(..., ge=0.0, le=50.0)
    voltage_v: float = Field(..., ge=50.0, le=500.0)
    current_a: float = Field(..., ge=0.0, le=100.0)
    humidity_pct: float = Field(..., ge=0.0, le=100.0)
    cycle_time_sec: float = Field(..., ge=1.0, le=500.0)
    solder_quality_score: float = Field(..., ge=0.0, le=100.0)
    ambient_noise_db: float = Field(..., ge=0.0, le=150.0)
    operating_hours: float = Field(..., ge=0.0, le=50000.0)
    maintenance_age_days: int = Field(..., ge=0, le=1000)
    category: str = Field(..., min_length=2, max_length=64)
    line_code: str = Field(..., min_length=2, max_length=32)


class PredictOneRequest(BaseModel):
    features: MLFeaturesInput
    threshold: float | None = Field(default=None, ge=0.05, le=0.95)


class PredictBatchRequest(BaseModel):
    items: list[MLFeaturesInput] = Field(..., min_length=1, max_length=200)
    threshold: float | None = Field(default=None, ge=0.05, le=0.95)


class LocalXAIRequest(BaseModel):
    inspection_id: int | None = None
    features: MLFeaturesInput | None = None
    threshold: float | None = Field(default=None, ge=0.05, le=0.95)


class ChatAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    session_uuid: str | None = Field(default=None, max_length=64)


class SQLQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    sql: str | None = Field(default=None, max_length=2000)


class RagSearchRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    top_k: int | None = Field(default=None, ge=1, le=10)


class WhatIfRequest(BaseModel):
    inspection_id: int | None = None
    product_sku: str | None = Field(default=None, max_length=40)
    absolute_overrides: dict[str, float] = Field(default_factory=dict)
    percent_changes: dict[str, float] = Field(default_factory=dict)
    threshold: float | None = Field(default=None, ge=0.05, le=0.95)


class ReportGenerateRequest(BaseModel):
    title: str = Field(
        default="Rapport Qualité & Maintenance Prédictive — Watts AI Copilot (Demo)",
        min_length=5,
        max_length=200,
    )
    category: str | None = None
    line_code: str | None = None


class EvaluationRunRequest(BaseModel):
    run_name: str = Field(default="Benchmark Demo Complet", min_length=3, max_length=120)
