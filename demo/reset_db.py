from __future__ import annotations

from demo.seed import seed_database


if __name__ == "__main__":
    counts = seed_database(reset=True)
    print(f"[DEMO DB RESET & SEEDED OK] {counts}")
