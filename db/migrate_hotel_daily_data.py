"""
Migração pontual: adiciona rooms_sold, beds_sold, total_revenue em
hotel_daily_data, faz o backfill a partir dos dados antigos, e (se o
SQLite suportar) remove as colunas antigas occupancy_pct e
reservations_next_7d.

Rode isso UMA VEZ:
    python db/migrate_hotel_daily_data.py

É seguro rodar de novo por engano — ele pula o que já foi feito.
"""

import sys
import os
import sqlite3

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db.database import execute, run_query


def column_exists(table, column):
    rows = run_query(f"PRAGMA table_info({table})")
    return any(r["name"] == column for r in rows)


def add_column_if_missing(table, column, coltype):
    if column_exists(table, column):
        print(f"[migração] coluna '{column}' já existe, pulando.")
        return
    execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")
    print(f"[migração] coluna '{column}' adicionada.")


print("Passo 1/3 — adicionando colunas novas...")
add_column_if_missing("hotel_daily_data", "rooms_sold", "INTEGER")
add_column_if_missing("hotel_daily_data", "beds_sold", "INTEGER")
add_column_if_missing("hotel_daily_data", "total_revenue", "NUMERIC(10,2)")

print("Passo 2/3 — preenchendo rooms_sold e total_revenue a partir dos dados antigos...")
if column_exists("hotel_daily_data", "occupancy_pct"):
    execute("""
        UPDATE hotel_daily_data
        SET rooms_sold = ROUND(occupancy_pct / 100.0 * (
            SELECT total_rooms FROM hotels WHERE hotels.id = hotel_daily_data.hotel_id
        ))
        WHERE rooms_sold IS NULL
    """)
    execute("""
        UPDATE hotel_daily_data
        SET total_revenue = adr * rooms_sold
        WHERE total_revenue IS NULL
    """)
    print("[migração] rooms_sold e total_revenue preenchidos.")
else:
    print("[migração] occupancy_pct não existe mais — já rodou essa migração antes.")

print("Passo 3/3 — removendo colunas antigas (occupancy_pct, reservations_next_7d)...")
sqlite_version = tuple(int(x) for x in sqlite3.sqlite_version.split("."))
if sqlite_version >= (3, 35, 0):
    for col in ["occupancy_pct", "reservations_next_7d"]:
        if column_exists("hotel_daily_data", col):
            execute(f"ALTER TABLE hotel_daily_data DROP COLUMN {col}")
            print(f"[migração] coluna '{col}' removida.")
else:
    print(f"[migração] Seu SQLite ({sqlite3.sqlite_version}) não suporta DROP COLUMN. "
          "As colunas antigas vão ficar aposentadas no banco, sem uso — sem problema.")

print("\nMigração concluída!")