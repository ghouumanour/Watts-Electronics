from __future__ import annotations

import logging
import re


class SecretRedactionFilter(logging.Filter):
    """Redacts credentials, Bearer tokens, API keys, and DB passwords from logs."""

    PATTERNS = [
        (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
        (re.compile(r"(password[\"'\s:=]+)[^\s,\"'}]+", re.IGNORECASE), r"\1[REDACTED]"),
        (re.compile(r"(secret[\"'\s:=]+)[^\s,\"'}]+", re.IGNORECASE), r"\1[REDACTED]"),
        (re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"), "[REDACTED_GEMINI_KEY]"),
        (re.compile(r"(postgresql(?:\+\w+)?://[^:/\s]+:)[^@\s]+(@)"), r"\1[REDACTED]\2"),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pattern, repl in self.PATTERNS:
            msg = pattern.sub(repl, msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("watts_copilot")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactionFilter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger
