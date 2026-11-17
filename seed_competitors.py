from datetime import date, timedelta
import sqlite3
import os

def seed_competitor_data(hotel_id: int = 1):
    competitors = [
        {"name": "Blue Tree Rio Poty", "rates": [310, 315, 320, 330, 380, 390, 385, 315, 320, 325, 335, 390, 400, 395]},
        {"name": "Ibis Teresina", "rates": [220, 220, 225, 230, 260, 270, 265, 225, 225, 230, 235, 270, 275, 270]},
        {"name": "Rede Andrade Luxor", "rates": [190, 195, 195, 200, 240, 250, 245, 195, 200, 200, 205, 250, 260, 250]}
    ]
    
    start_date = date(2026, 11, 2)
    db_path = "hotelpulse_mvp/hotelpulse.db"
    
    print(f"[db] A ligar ao banco de dados em: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Recria a tabela garantindo que a coluna hotel_id existe
    cursor.execute("DROP TABLE IF EXISTS competitor_rates")
    cursor.execute("""
        CREATE TABLE competitor_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_id INTEGER,
            competitor_name TEXT,
            date TEXT,
            rate REAL
        )
    """)
    
    print("[db] A inserir tarifas dos concorrentes...")
    for comp in competitors:
        comp_name = comp["name"]
        for i, rate in enumerate(comp["rates"]):
            current_date = start_date + timedelta(days=i)
            date_str = current_date.strftime("%Y-%m-%d")
            
            cursor.execute("""
                INSERT INTO competitor_rates (hotel_id, competitor_name, date, rate)
                VALUES (?, ?, ?, ?)
            """, (hotel_id, comp_name, date_str, float(rate)))

    conn.commit()
    conn.close()
    print("[db] Tarifas carregadas com sucesso absoluto!")

if __name__ == "__main__":
    seed_competitor_data()