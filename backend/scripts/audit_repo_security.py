from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_TRACKED_EXTENSIONS = {".env", ".db", ".sqlite", ".sqlite3", ".csv", ".xlsx", ".parquet", ".pkl", ".joblib"}
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{25,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY"),
]


def run_security_audit() -> int:
    res = subprocess.run(
        ["git", "ls-files"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        print("WARN: git ls-files non disponible ou dépôt sans fichiers indexés.")
        return 0

    issues: list[str] = []
    for rel in res.stdout.splitlines():
        p = PROJECT_ROOT / rel
        if not p.exists():
            continue
        if rel == ".env" or (rel.startswith(".env.") and rel != ".env.example"):
            issues.append(f"Fichier d'environnement suivi par Git interdit : {rel}")
        if p.suffix.lower() in FORBIDDEN_TRACKED_EXTENSIONS:
            issues.append(f"Extension sensible suivie par Git interdite : {rel}")
        if p.is_file() and p.stat().st_size < 512_000:
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
                for pat in SECRET_PATTERNS:
                    if pat.search(content):
                        issues.append(f"Motif de secret potentiel détecté dans : {rel}")
            except OSError:
                pass

    if issues:
        print("SECURITY AUDIT FAILED:")
        for item in issues:
            print(" -", item)
        return 1

    print("[SECURITY AUDIT OK] Aucun secret ni fichier sensible suivi par Git.")
    return 0


if __name__ == "__main__":
    sys.exit(run_security_audit())
