"""Idempotent PostgreSQL schema migration runner for cloud/ECS deployments."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

try:
    import psycopg
except ImportError:
    psycopg = None


try:
    from src.health_monitor import resolve_database_url
except ImportError:
    from health_monitor import resolve_database_url


def run_migrations(
    database_url: str,
    migration_path: Path,
    connector: Any = None,
) -> None:
    if not database_url.strip():
        raise ValueError("DATABASE_URL (or DB_HOST) is required to run migrations")
    if not migration_path.exists():
        raise ValueError(f"Migration file not found: {migration_path}")
    sql = migration_path.read_text(encoding="utf-8")
    connect = connector or (psycopg.connect if psycopg is not None else None)
    if connect is None:
        raise RuntimeError("psycopg is required to run PostgreSQL migrations")
    with connect(database_url) as conn:
        conn.execute(sql)
        conn.commit()


def main() -> int:
    database_url = resolve_database_url()
    migration_path = Path(os.getenv("MIGRATION_FILE", "/app/migrations/001_init.sql"))
    run_migrations(database_url, migration_path)
    print(f"Applied migration cleanly: {migration_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
