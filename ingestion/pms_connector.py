import requests
from datetime import datetime
from db.database import execute, run_query

class BasePMSConnector:
    """Classe base para padronizar qualquer PMS."""
    def __init__(self, api_key: str, hotel_id: str):
        self.api_key = api_key
        self.hotel_id = hotel_id

    def fetch_pickup_data(self, start_date: str, end_date: str) -> list[dict]:
        raise NotImplementedError("Implementar no conector específico")


class CloudbedsConnector(BasePMSConnector):
    """Exemplo de conector para um PMS específico (ex: Cloudbeds)."""
    BASE_URL = "https://api.cloudbeds.com/api/v1"

    def fetch_pickup_data(self, start_date: str, end_date: str) -> list[dict]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        params = {
            "property_id": self.hotel_id,
            "created_from": start_date,
            "created_to": end_date
        }
        response = requests.get(f"{self.BASE_URL}/getReservations", headers=headers, params=params)
        
        if response.status_code != 200:
            raise Exception(f"Erro na API do PMS: {response.text}")

        raw_data = response.json().get("data", [])
        return self._transform_data(raw_data)

    def _transform_data(self, raw_data: list) -> list[dict]:
        """Normaliza os dados para o padrão do HotelPulse."""
        normalized = []
        for item in raw_data:
            normalized.append({
                "booking_date": item["bookingDate"],
                "checkin_date": item["startDate"],
                "checkout_date": item["endDate"],
                "rooms_count": item["roomsCount"],
                "total_amount": item["total"],
                "status": item["status"]
            })
        return normalized