from __future__ import annotations

from urllib.parse import urlparse

from app.core.config import Settings


class SecurityViolationError(RuntimeError):
    """Raised when Fail-Closed environment isolation checks fail."""


def _check_patterns(label: str, value: str, forbidden: list[str]) -> None:
    lowered = (value or "").lower()
    for pattern in forbidden:
        if pattern and pattern in lowered:
            raise SecurityViolationError(
                f"FAIL-CLOSED: '{label}' contains forbidden production pattern '{pattern}' while APP_MODE=demo."
            )


def validate_fail_closed(settings: Settings) -> None:
    """
    Fail-Closed startup validation:
    1. Reject placeholder or short JWT secrets.
    2. In demo mode, forbid any production DB host, path, model dir, or RAG dir pattern.
    3. Verify DATABASE_RO_URL uses a separate read-only DB role when PostgreSQL is configured.
    """
    secret = settings.JWT_SECRET_KEY or ""
    if secret.startswith("CHANGE_ME") or len(secret) < 32:
        raise SecurityViolationError(
            "FAIL-CLOSED: JWT_SECRET_KEY must be set to a non-default secret of at least 32 characters."
        )

    if settings.APP_MODE == "demo":
        forbidden = settings.forbidden_patterns_list
        _check_patterns("DATABASE_URL", settings.DATABASE_URL, forbidden)
        _check_patterns("DATABASE_RO_URL", settings.DATABASE_RO_URL, forbidden)
        _check_patterns("ML_MODEL_DIR", settings.ML_MODEL_DIR, forbidden)
        _check_patterns("RAG_DOCS_DIR", settings.RAG_DOCS_DIR, forbidden)

        if not settings.DATABASE_RO_URL:
            raise SecurityViolationError("FAIL-CLOSED: DATABASE_RO_URL must be configured.")

        if settings.DATABASE_URL.startswith("postgresql") and settings.DATABASE_RO_URL.startswith("postgresql"):
            rw_user = urlparse(settings.DATABASE_URL).username
            ro_user = urlparse(settings.DATABASE_RO_URL).username
            if not ro_user or rw_user == ro_user:
                raise SecurityViolationError(
                    "FAIL-CLOSED: DATABASE_RO_URL must use a dedicated read-only PostgreSQL role distinct from DATABASE_URL."
                )
