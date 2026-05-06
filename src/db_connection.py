from __future__ import annotations

import os
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.path_utils import repo_root


def get_engine() -> Engine:
    dotenv_try()
    url = os.environ.get("DATABASE_URL")
    if url:
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        elif not url.startswith("postgresql+"):
            pass
        return create_engine(url, future=True)
    pwd = quote_plus(os.environ.get("POSTGRES_PASSWORD", "insurance"))
    user = os.environ.get("POSTGRES_USER", "insurance")
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ.get("POSTGRES_DB", "insurance_dw")
    return create_engine(
        f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}",
        future=True,
    )


def dotenv_try() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(repo_root() / ".env")
    except ImportError:
        pass


def run_sql_file(engine: Engine, path: str) -> None:
    sql_path = repo_root() / path
    stmt = sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(stmt))
