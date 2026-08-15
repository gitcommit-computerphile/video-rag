"""Apply db/schema.sql against DATABASE_URL. Idempotent (all DDL uses IF NOT EXISTS)."""

from pathlib import Path

import psycopg

from videorag.config import settings


def main() -> None:
    schema_path = Path(__file__).parent / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        conn.execute(schema_sql)

    print("Schema applied successfully.")


if __name__ == "__main__":
    main()
