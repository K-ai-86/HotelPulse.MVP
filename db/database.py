"""
Camada de acesso ao banco de dados.
Usa SQLAlchemy puro (Core), sem ORM, para manter o projeto simples
e fácil de entender/estender.
"""

import os
import sys
import pandas as pd
from datetime import date, timedelta
from sqlalchemy import create_engine, text

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DATABASE_URL

engine = create_engine(DATABASE_URL, future=True)

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def init_db():
    """Cria as tabelas caso não existam. Idempotente."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    # SQLite não entende SERIAL nem alguns tipos do Postgres —
    # fazemos uma adaptação simples para permitir testes locais.
    if DATABASE_URL.startswith("sqlite"):
        schema_sql = (
            schema_sql
            .replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
            .replace("TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "TEXT DEFAULT CURRENT_TIMESTAMP")
        )

    statements = [s.strip() for s in schema_sql.split(";") if s.strip()]

    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))

    print(f"[db] Banco inicializado em: {DATABASE_URL}")


def run_query(sql, params=None):
    """Executa um SELECT e retorna lista de dicts."""
    with engine.connect() as conn:
        result = conn.execute(text(sql), params or {})
        return [dict(row._mapping) for row in result]


def execute(sql, params=None):
    """Executa um INSERT/UPDATE/DELETE."""
    with engine.begin() as conn:
        conn.execute(text(sql), params or {})


# ==========================================
# NOVAS FUNÇÕES AUXILIARES DE LOGS DE ERRO
# ==========================================

def save_system_log(level: str, module: str, message: str, traceback_str: str = None, user_id: int = None):
    """Grava um log de erro ou aviso diretamente no banco de dados."""
    sql = """
        INSERT INTO system_logs (level, module, message, traceback, user_id)
        VALUES (:level, :module, :message, :traceback, :user_id)
    """
    execute(sql, {
        "level": level,
        "module": module,
        "message": message,
        "traceback": traceback_str,
        "user_id": user_id
    })


def get_error_logs(limit: int = 100, level_filter: str = None):
    """Busca os logs de erro para exibição nos relatórios."""
    query_str = "SELECT id, timestamp, level, module, message, traceback, user_id FROM system_logs"
    params = {"limit": limit}
    
    if level_filter:
        query_str += " WHERE level = :level"
        params["level"] = level_filter
        
    query_str += " ORDER BY timestamp DESC LIMIT :limit"
    
    with engine.connect() as conn:
        return pd.read_sql(text(query_str), conn, params=params)


if __name__ == "__main__":
    init_db()

    from datetime import date, timedelta
import pandas as pd
from sqlalchemy import text

def get_available_months_and_dates(hotel_id: int = 1):
    """
    Busca no banco de dados todas as datas disponíveis a partir de hoje.
    Se o banco estiver sem datas futuras, gera o calendário automaticamente.
    """
    today_str = date.today().strftime("%Y-%m-%d")
    
    sql = """
        SELECT DISTINCT date 
        FROM hotel_daily_data 
        WHERE hotel_id = :hotel_id AND date >= :today
        ORDER BY date ASC
    """
    
    try:
        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn, params={"hotel_id": hotel_id, "today": today_str})
    except Exception:
        df = pd.DataFrame()

    if df.empty:
        future_dates = [date.today() + timedelta(days=i) for i in range(180)]
        df = pd.DataFrame({"date": future_dates})
        
    df["date"] = pd.to_datetime(df["date"])
    return df