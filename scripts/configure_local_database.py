"""Configure the local PostgreSQL URL without displaying the password."""

from __future__ import annotations

from getpass import getpass
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL


ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
DATABASE_NAME = "meditrack"


def main() -> int:
    if not ENV_FILE.exists():
        raise SystemExit(".env is missing; restore it from .env.example first.")

    contents = ENV_FILE.read_text(encoding="utf-8")
    url_lines = [line for line in contents.splitlines() if line.startswith("DATABASE_URL=")]
    if len(url_lines) != 1:
        raise SystemExit("Expected exactly one DATABASE_URL entry in .env; no changes made.")
    current_url = url_lines[0].partition("=")[2].strip()
    if current_url and "YOUR_PASSWORD" not in current_url:
        raise SystemExit(".env already contains a database URL; it was left unchanged.")

    username = input("PostgreSQL username [postgres]: ").strip() or "postgres"
    password = getpass("PostgreSQL password (input is hidden): ")
    if not password:
        raise SystemExit("Password cannot be blank; .env was not changed.")

    # Authenticate against the maintenance database before touching project config.
    with psycopg.connect(
        host="localhost", port=5432, dbname="postgres", user=username,
        password=password, connect_timeout=5, autocommit=True,
    ) as conn:
        conn.execute("SELECT 1").fetchone()
        present = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (DATABASE_NAME,)
        ).fetchone()
        if not present:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DATABASE_NAME)))

    url = URL.create(
        "postgresql+psycopg", username=username, password=password,
        host="localhost", port=5432, database=DATABASE_NAME,
    ).render_as_string(hide_password=False)
    updated = contents.replace(url_lines[0], f"DATABASE_URL={url}", 1)
    ENV_FILE.write_text(updated, encoding="utf-8", newline="\n")
    print("PostgreSQL connection verified; meditrack database is ready.")
    print("Local .env updated. Password was not displayed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except psycopg.Error as exc:
        # Database exceptions may contain connection details; keep output generic.
        raise SystemExit(
            f"PostgreSQL connection failed ({exc.sqlstate or 'connection error'}). "
            "Check the username and password; .env was not changed."
        ) from None
