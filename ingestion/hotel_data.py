"""
Ingestão de dados do próprio hotel.

No MVP real, este módulo teria 3 caminhos possíveis, do mais simples
ao mais automatizado:

  1. MANUAL   -> gestor preenche uma planilha/formulário (mais rápido de lançar)
  2. IMPORT   -> hotel exporta CSV do PMS diariamente e o sistema importa
  3. API      -> integração direta com o PMS (Omnibees, HITS, etc.)

Comece pela opção 1 ou 2. A opção 3 só compensa quando você tiver
volume de clientes suficiente para justificar o custo de integração
com cada PMS (eles não são padronizados).
"""

import sys
import os
import pandas as pd
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.database import execute, run_query


def upsert_hotel(name: str, city: str, total_rooms: int) -> int:
    """Cria o hotel se não existir e retorna o id."""
    existing = run_query(
        "SELECT id FROM hotels WHERE name = :name AND city = :city",
        {"name": name, "city": city},
    )
    if existing:
        return existing[0]["id"]

    execute(
        "INSERT INTO hotels (name, city, total_rooms) VALUES (:name, :city, :rooms)",
        {"name": name, "city": city, "rooms": total_rooms},
    )
    result = run_query(
        "SELECT id FROM hotels WHERE name = :name AND city = :city",
        {"name": name, "city": city},
    )
    return result[0]["id"]


def import_daily_data(hotel_id: int, date: str, rooms_sold: int,
                       adr: float, rooms_available: int,
                       beds_sold: int = None, total_revenue: float = None):
    """
    Importa (ou atualiza) os dados diários de um hotel.

    A ocupação (%) não é mais armazenada aqui — ela é CALCULADA a
    partir de rooms_sold / total_rooms sempre que precisamos dela
    (isso vai acontecer em engine/revenue_engine.py). Guardar só o
    dado bruto que o PMS informa evita ter dois números (ocupação
    digitada + ocupação calculada) que podem ficar desalinhados.
    """
    existing = run_query(
        "SELECT id FROM hotel_daily_data WHERE hotel_id = :hid AND date = :date",
        {"hid": hotel_id, "date": date},
    )

    params = {
        "hid": hotel_id, "date": date, "rooms_sold": rooms_sold,
        "beds_sold": beds_sold, "adr": adr, "revenue": total_revenue,
        "rooms": rooms_available,
    }

    if existing:
        execute(
            """
            UPDATE hotel_daily_data
            SET rooms_sold = :rooms_sold, beds_sold = :beds_sold, adr = :adr,
                total_revenue = :revenue, rooms_available = :rooms
            WHERE hotel_id = :hid AND date = :date
            """,
            params,
        )
    else:
        execute(
            """
            INSERT INTO hotel_daily_data
                (hotel_id, date, rooms_sold, beds_sold, adr, total_revenue, rooms_available)
            VALUES (:hid, :date, :rooms_sold, :beds_sold, :adr, :revenue, :rooms)
            """,
            params,
        )

def import_from_dataframe(hotel_id: int, df):
    """
    Colunas esperadas: date, rooms_sold, adr, rooms_available.
    Opcionais: beds_sold, total_revenue.
    """
    required_cols = {"date", "rooms_sold", "adr", "rooms_available"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Colunas obrigatórias faltando no arquivo: {missing}")

    for _, row in df.iterrows():
        import_daily_data(
            hotel_id=hotel_id,
            date=pd.to_datetime(row["date"]).strftime("%Y-%m-%d"),
            rooms_sold=int(row["rooms_sold"]),
            adr=float(row["adr"]),
            rooms_available=int(row["rooms_available"]),
            beds_sold=int(row["beds_sold"]) if "beds_sold" in df.columns and pd.notna(row["beds_sold"]) else None,
            total_revenue=float(row["total_revenue"]) if "total_revenue" in df.columns and pd.notna(row["total_revenue"]) else None,
        )
    return len(df)


def import_from_csv(hotel_id: int, csv_path: str):
    """Caminho usado por scripts/cron rodando no servidor (lê do disco)."""
    df = pd.read_csv(csv_path)
    n = import_from_dataframe(hotel_id, df)
    print(f"[hotel_data] Importadas {n} linhas do CSV para hotel_id={hotel_id}")

def import_from_excel(hotel_id: int, excel_path: str, sheet_name=0):
    """
    Mesma lógica do import_from_csv, mas lendo um arquivo Excel (.xlsx).
    sheet_name=0 pega a primeira aba da planilha; se o hotel usar
    outra aba, pode passar o nome dela, ex: sheet_name="Relatório Diário".
    """
    df = pd.read_excel(excel_path, sheet_name=sheet_name)
    n = import_from_dataframe(hotel_id, df)
    print(f"[hotel_data] Importadas {n} linhas do Excel para hotel_id={hotel_id}")