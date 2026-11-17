"""
Diagnóstico: mostra QUAL arquivo de banco está sendo usado e quais colunas
cada tabela tem de verdade. Rode na mesma pasta de onde você roda o streamlit.
"""
import os
import sys

# permite rodar de qualquer pasta (a pasta atual continua definindo o caminho do .db)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import inspect, text
from config import DATABASE_URL
from db.database import engine

print("Pasta atual (cwd):", os.getcwd())
print("DATABASE_URL:     ", DATABASE_URL)

if DATABASE_URL.startswith("sqlite"):
    caminho = DATABASE_URL.replace("sqlite:///", "")
    print("Arquivo do banco: ", os.path.abspath(caminho))
    print("Existe?           ", os.path.exists(caminho))

insp = inspect(engine)
with engine.connect() as conn:
    for tabela in insp.get_table_names():
        colunas = [c["name"] for c in insp.get_columns(tabela)]
        n = conn.execute(text(f"SELECT COUNT(*) FROM {tabela}")).scalar()
        print(f"\n{tabela}  ({n} linhas)\n  colunas: {colunas}")