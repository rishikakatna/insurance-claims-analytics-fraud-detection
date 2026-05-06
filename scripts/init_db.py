"""Apply DDL and views to PostgreSQL."""

from __future__ import annotations

from src.db_connection import get_engine, run_sql_file


def main() -> None:
    eng = get_engine()
    run_sql_file(eng, "sql/01_ddl.sql")
    run_sql_file(eng, "sql/02_views.sql")
    print("Database schema and views applied.")


if __name__ == "__main__":
    main()
