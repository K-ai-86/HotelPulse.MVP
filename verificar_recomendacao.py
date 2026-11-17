
from db.database import run_query

resultado = run_query(
    """
    SELECT date, action, message
    FROM recommendations
    WHERE hotel_id = :hid
      AND action = :acao
    ORDER BY date
    LIMIT 1
    """,
    {"hid": 1, "acao": "aumentar"}
)

for item in resultado:
    print(item["message"])
