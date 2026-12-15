from sqlalchemy import create_engine, text
from config import DATABASE_URL, ROOT

def get_engine():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured. Copy .env.example to .env and set the credentials created for your PostgreSQL installation.")
    return create_engine(DATABASE_URL, pool_pre_ping=True)

def initialize_schema(engine=None):
    engine = engine or get_engine()
    with engine.begin() as conn:
        for path in [ROOT / "database" / "schema.sql", ROOT / "sql" / "indexes.sql", ROOT / "sql" / "views.sql"]:
            sql = path.read_text(encoding="utf-8")
            for statement in sql.split(";"):
                if statement.strip(): conn.exec_driver_sql(statement)

def query_df(sql, params=None):
    import pandas as pd
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})
