import requests
from datetime import datetime, timedelta
from db.database import execute

def fetch_competitor_rates_api(hotel_competitor_id: str, checkin_date: str, api_token: str):
    """
    Exemplo genérico de chamada para API de Rate Shopper.
    """
    url = "https://api.rateshopper-provider.com/v1/rates"
    headers = {"X-API-KEY": api_token}
    params = {
        "competitor_id": hotel_competitor_id,
        "checkin": checkin_date,
        "nights": 1
    }
    
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        
        # Salva diretamente no banco do HotelPulse
        sql = """
            INSERT INTO competitor_rates (competitor_id, date, rate, source, updated_at)
            VALUES (:comp_id, :date, :rate, :source, CURRENT_TIMESTAMP)
        """
        execute(sql, {
            "comp_id": hotel_competitor_id,
            "date": checkin_date,
            "rate": data.get("price"),
            "source": data.get("ota_name", "OTA_API")
        })
        return data.get("price")
    else:
        raise Exception(f"Falha ao buscar preços do concorrente: {response.text}")