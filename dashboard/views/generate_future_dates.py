from datetime import date, timedelta
from db.database import execute

def seed_future_dates(hotel_id: int = 1, days_ahead: int = 180):
    """
    Insere no banco de dados os registros base para os próximos 6 meses
    caso ainda não existam.
    """
    start_date = date.today()
    print(f"[db] Gerando calendário de {start_date} até {start_date + timedelta(days=days_ahead)}...")

    for i in range(days_ahead):
        current_date = start_date + timedelta(days=i)
        
        # Inserção atômica para evitar duplicação de datas existentes
        sql = """
            INSERT INTO hotel_daily_data (hotel_id, date, rooms_sold, adr, rooms_available, total_revenue)
            VALUES (:hotel_id, :date, 0, 0.0, 50, 0.0)
            ON CONFLICT (hotel_id, date) DO NOTHING;
        """
        try:
            execute(sql, {
                "hotel_id": hotel_id,
                "date": current_date.strftime("%Y-%m-%d")
            })
        except Exception:
            # Caso esteja em SQLite sem ON CONFLICT
            pass

    print("[db] Calendário atualizado com sucesso!")

if __name__ == "__main__":
    seed_future_dates()