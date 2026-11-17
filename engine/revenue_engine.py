"""
MOTOR DE REVENUE MANAGEMENT

Este é o coração do HotelPulse. Segue a recomendação da seção 18
do projeto original: comece com REGRAS + ESTATÍSTICA, não com uma
IA sofisticada. É mais barato, mais previsível e mais fácil de
explicar/depurar quando uma recomendação parecer estranha.

Fluxo:
  1. Carrega dados do hotel (pandas)
  2. Carrega dados de concorrência e agrega (média/min/max) por data
  3. Aplica as regras de decisão
  4. Gera recomendação estruturada + mensagem em linguagem natural
  5. Grava no banco (tabela recommendations)
"""

import sys
import os
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.database import run_query, execute
from config import RULES


def load_hotel_data(hotel_id: int) -> pd.DataFrame:
    hotel = run_query("SELECT total_rooms FROM hotels WHERE id = :hid", {"hid": hotel_id})[0]
    total_rooms = hotel["total_rooms"]

    rows = run_query(
        "SELECT * FROM hotel_daily_data WHERE hotel_id = :hid ORDER BY date",
        {"hid": hotel_id},
    )
    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df["rooms_sold"] = df["rooms_sold"].astype(int)
    df["adr"] = df["adr"].astype(float)

    # Ocupação: agora é CALCULADA a partir de rooms_sold, não vem mais
    # digitada. total_rooms vem do cadastro do hotel (tabela hotels).
    df["occupancy_pct"] = (df["rooms_sold"] / total_rooms * 100).round(1)

    # RevPAR: usa a receita real do PMS quando o hotel informou
    # (mais preciso); se não informou, estima com ADR × ocupação.
    def calc_revpar(row):
        if pd.notna(row.get("total_revenue")):
            return round(row["total_revenue"] / total_rooms, 2)
        return round(row["adr"] * row["occupancy_pct"] / 100, 2)

    df["revpar"] = df.apply(calc_revpar, axis=1)

    return df


def load_competitor_data(hotel_id: int) -> pd.DataFrame:
    rows = run_query(
        """
        SELECT cr.date, cr.rate, c.name AS competitor_name
        FROM competitor_rates cr
        JOIN competitors c ON c.id = cr.competitor_id
        WHERE c.hotel_id = :hid
        ORDER BY cr.date
        """,
        {"hid": hotel_id},
    )
    return pd.DataFrame(rows)


def aggregate_competitor_rates(comp_df: pd.DataFrame) -> pd.DataFrame:
    """Agrega tarifas de concorrência por data: média, mínimo, máximo."""
    if comp_df.empty:
        return pd.DataFrame(columns=["date", "market_avg", "market_min", "market_max"])

    agg = comp_df.groupby("date")["rate"].agg(
        market_avg="mean", market_min="min", market_max="max"
    ).reset_index()
    return agg


def classify_demand(row, rules) -> str:
    """Classifica o nível de demanda com base em ocupação e reservas futuras."""
    if row["occupancy_pct"] >= rules["high_occupancy_threshold"]:
        return "alta"
    if row["occupancy_pct"] <= rules["low_occupancy_threshold"]:
        return "baixa"
    return "media"



def decide_action(row, rules) -> dict:
    """
    Decide a ação tarifária usando primeiro os dados do próprio hotel.
    A concorrência funciona como informação complementar.
    """

    current_rate = float(row["adr"])
    occupancy = float(row["occupancy_pct"])
    rooms_available = row.get("rooms_available")
    total_rooms = row.get("total_rooms")

    demand_level = classify_demand(row, rules)

    # Calcula a disponibilidade percentual
    availability_pct = None

    if pd.notna(rooms_available) and total_rooms:
        availability_pct = (float(rooms_available) / float(total_rooms)) * 100

    # Compara a tarifa do hotel com a média dos concorrentes
    market_avg = row.get("market_avg")
    competitor_premium = None

    if pd.notna(market_avg) and current_rate > 0:
        competitor_premium = (float(market_avg) - current_rate) / current_rate

    # REGRA 1: AUMENTAR
    # Não depende mais da existência de tarifas dos concorrentes.
    if (
        demand_level == "alta"
        and availability_pct is not None
        and availability_pct <= rules["low_availability_pct"]
    ):
        low, high = rules["increase_range"]

        return {
            "action": "aumentar",
            "demand_level": demand_level,
            "suggested_rate_min": round(current_rate * (1 + low), 2),
            "suggested_rate_max": round(current_rate * (1 + high), 2),
        }

    # REGRA 2: PROMOVER
    if (
        demand_level == "baixa"
        and (
            competitor_premium is None
            or competitor_premium < 0.05
        )
    ):
        low, high = rules["discount_range"]

        return {
            "action": "promover",
            "demand_level": demand_level,
            "suggested_rate_min": round(current_rate * (1 - high), 2),
            "suggested_rate_max": round(current_rate * (1 - low), 2),
        }

    # REGRA 3: MANTER
    return {
        "action": "manter",
        "demand_level": demand_level,
        "suggested_rate_min": current_rate,
        "suggested_rate_max": current_rate,
    }



def build_message(hotel_name: str, date_str: str, row: dict, decision: dict) -> str:
    """Gera uma justificativa clara para cada recomendação tarifária."""

    action = decision["action"]
    current_rate = float(row["adr"])
    occupancy = float(row["occupancy_pct"])

    rooms_available = row.get("rooms_available")
    total_rooms = row.get("total_rooms")

    market_min = row.get("market_min")
    market_max = row.get("market_max")

    # Informações de disponibilidade
    if pd.notna(rooms_available):
        availability_text = f"Quartos disponíveis: {int(rooms_available)}"
    else:
        availability_text = "Disponibilidade não informada"

    # Informações de mercado, quando existirem
    market_text = ""

    if pd.notna(market_min) and pd.notna(market_max):
        market_text = (
            f"\nFaixa de tarifas dos concorrentes: "
            f"R$ {market_min:.2f} a R$ {market_max:.2f}"
        )

    # Justificativa conforme a decisão
    if action == "aumentar":
        header = "OPORTUNIDADE DE AUMENTO DE TARIFA"

        justification = (
            f"A ocupação atingiu {occupancy:.1f}% e o hotel "
            f"possui apenas {int(rooms_available)} quartos disponíveis. "
            "A combinação de ocupação elevada e baixa disponibilidade "
            "indica oportunidade de reposicionar a tarifa."
        )

        recommendation = (
            f"Faixa sugerida: R$ {decision['suggested_rate_min']:.2f} "
            f"a R$ {decision['suggested_rate_max']:.2f}."
        )

    elif action == "promover":
        header = "ATENÇÃO: OCUPAÇÃO BAIXA"

        justification = (
            f"A ocupação está em {occupancy:.1f}%, indicando "
            "demanda fraca segundo os parâmetros do motor. "
            "Uma ação promocional pode estimular as vendas."
        )

        recommendation = (
            f"Faixa promocional sugerida: "
            f"R$ {decision['suggested_rate_min']:.2f} "
            f"a R$ {decision['suggested_rate_max']:.2f}."
        )

    else:
        header = "MANTER TARIFA ATUAL"

        justification = (
            f"A ocupação está em {occupancy:.1f}%. "
            "Os critérios definidos para aumento ou promoção "
            "não foram atendidos simultaneamente. "
            "A recomendação é preservar a tarifa atual."
        )

        recommendation = (
            f"Manter a tarifa em R$ {current_rate:.2f}."
        )

    return (
        f"{header}\n\n"
        f"Hotel: {hotel_name}\n"
        f"Data: {date_str}\n\n"
        f"INDICADORES\n"
        f"Ocupação: {occupancy:.1f}%\n"
        f"Tarifa atual: R$ {current_rate:.2f}\n"
        f"{availability_text}"
        f"{market_text}\n\n"
        f"ANÁLISE\n"
        f"{justification}\n\n"
        f"RECOMENDAÇÃO\n"
        f"{recommendation}"
    )


def run_engine_for_hotel(hotel_id: int):
    """
    Ponto de entrada principal: roda o motor completo para um hotel
    e grava as recomendações no banco.
    """
    hotel_info = run_query("SELECT * FROM hotels WHERE id = :hid", {"hid": hotel_id})
    if not hotel_info:
        raise ValueError(f"Hotel {hotel_id} não encontrado")
    hotel = hotel_info[0]

    hotel_df = load_hotel_data(hotel_id)
    if hotel_df.empty:
        print(f"[revenue_engine] Sem dados para hotel_id={hotel_id}")
        return []

    comp_df = load_competitor_data(hotel_id)
    comp_agg = aggregate_competitor_rates(comp_df)

    merged = hotel_df.merge(comp_agg, on="date", how="left")
    merged["total_rooms"] = hotel["total_rooms"]

    results = []
    for _, row in merged.iterrows():
        decision = decide_action(row, RULES)
        message = build_message(hotel["name"], str(row["date"]), row, decision)

        results.append({
            "hotel_id": hotel_id,
            "date": str(row["date"]),
            "current_rate": float(row["adr"]),
            "market_min": float(row["market_min"]) if pd.notna(row.get("market_min")) else None,
            "market_max": float(row["market_max"]) if pd.notna(row.get("market_max")) else None,
            "occupancy_pct": float(row["occupancy_pct"]),
            "demand_level": decision["demand_level"],
            "action": decision["action"],
            "suggested_rate_min": decision["suggested_rate_min"],
            "suggested_rate_max": decision["suggested_rate_max"],
            "message": message,
        })

        _save_recommendation(results[-1])

    print(f"[revenue_engine] {len(results)} recomendações geradas para hotel_id={hotel_id}")
    return results


def _save_recommendation(rec: dict):
    existing = run_query(
        "SELECT id FROM recommendations WHERE hotel_id = :hid AND date = :date",
        {"hid": rec["hotel_id"], "date": rec["date"]},
    )
    if existing:
        execute(
            """
            UPDATE recommendations SET
                current_rate = :current_rate, market_min = :market_min, market_max = :market_max,
                occupancy_pct = :occupancy_pct, demand_level = :demand_level, action = :action,
                suggested_rate_min = :suggested_rate_min, suggested_rate_max = :suggested_rate_max,
                message = :message
            WHERE hotel_id = :hotel_id AND date = :date
            """,
            rec,
        )
    else:
        execute(
            """
            INSERT INTO recommendations
                (hotel_id, date, current_rate, market_min, market_max, occupancy_pct,
                 demand_level, action, suggested_rate_min, suggested_rate_max, message)
            VALUES
                (:hotel_id, :date, :current_rate, :market_min, :market_max, :occupancy_pct,
                 :demand_level, :action, :suggested_rate_min, :suggested_rate_max, :message)
            """,
            rec,
        )


def compute_dashboard_summary(hotel_id: int) -> dict:
    """
    Calcula os números agregados usados no topo do dashboard:
    ocupação média, ADR médio, RevPAR médio, receita total, diárias
    vendidas, e a variação (%) de cada métrica vs. a primeira metade
    do período disponível (proxy simples de "mês anterior" enquanto
    não há histórico de meses completos).
    """
    hotel = run_query("SELECT * FROM hotels WHERE id = :hid", {"hid": hotel_id})[0]
    df = load_hotel_data(hotel_id)

    if df.empty:
        return {}

    # occupancy_pct, revpar e rooms_sold já vêm prontos do load_hotel_data —
    # não recalcular aqui de novo.

    midpoint = max(len(df) // 2, 1)
    recent = df.iloc[midpoint:]
    previous = df.iloc[:midpoint]

    def pct_change(new_val, old_val):
        if not old_val:
            return 0.0
        return round(((new_val - old_val) / old_val) * 100, 1)

    latest = df.iloc[-1]

    summary = {
        "hotel_name": hotel["name"],
        "city": hotel["city"],
        "total_rooms": hotel["total_rooms"],
        "occupancy_avg": round(recent["occupancy_pct"].mean(), 1),
        "occupancy_delta": pct_change(recent["occupancy_pct"].mean(), previous["occupancy_pct"].mean()),
        "adr_avg": round(recent["adr"].mean(), 0),
        "adr_delta": pct_change(recent["adr"].mean(), previous["adr"].mean()),
        "revpar_avg": round(recent["revpar"].mean(), 0),
        "revpar_delta": pct_change(recent["revpar"].mean(), previous["revpar"].mean()),
        "rooms_available_latest": int(latest["rooms_available"]),
        "revenue_total": round(df["total_revenue"].fillna(df["adr"] * df["rooms_sold"]).sum(), 0),
        "rooms_sold_total": int(df["rooms_sold"].sum()),
        "occupancy_month_avg": round(df["occupancy_pct"].mean(), 1),
        "adr_month_avg": round(df["adr"].mean(), 0),
    }
    return summary


def get_metrics_for_date(hotel_id: int, target_date: str) -> dict:
    """
    Retorna as métricas de UM dia específico (não uma média de período),
    junto com a variação em relação ao dia disponível anterior.

    Se não existir dado exato pra target_date, usa o dia disponível
    mais próximo PARA TRÁS, e sinaliza isso em "is_exact".
    """
    df = load_hotel_data(hotel_id)
    hotel = run_query("SELECT total_rooms FROM hotels WHERE id = :hid", {"hid": hotel_id})[0]

    if df.empty:
        return {}

    df = df.sort_values("date")
    disponiveis = df[df["date"] <= target_date]

    if disponiveis.empty:
        return {}

    row = disponiveis.iloc[-1]
    anterior = disponiveis.iloc[-2] if len(disponiveis) >= 2 else None

    def pct_change(new, old):
        if not old:
            return 0.0
        return round(((new - old) / old) * 100, 1)

    return {
        "date_used": row["date"],
        "is_exact": row["date"] == target_date,
        "occupancy_pct": row["occupancy_pct"],
        "occupancy_delta": pct_change(row["occupancy_pct"], anterior["occupancy_pct"]) if anterior is not None else 0.0,
        "adr": row["adr"],
        "adr_delta": pct_change(row["adr"], anterior["adr"]) if anterior is not None else 0.0,
        "revpar": row["revpar"],
        "revpar_delta": pct_change(row["revpar"], anterior["revpar"]) if anterior is not None else 0.0,
        "rooms_available": row["rooms_available"],
        "total_rooms": hotel["total_rooms"],
    }

def compute_competitive_position(hotel_id: int, on_date: str = None) -> pd.DataFrame:
    """Retorna tabela comparando a tarifa do hotel com cada concorrente numa data."""
    hotel_df = load_hotel_data(hotel_id)
    comp_df = load_competitor_data(hotel_id)
    hotel_info = run_query("SELECT name FROM hotels WHERE id = :hid", {"hid": hotel_id})[0]

    if hotel_df.empty or comp_df.empty:
        return pd.DataFrame()

    target_date = on_date or hotel_df["date"].iloc[-1]
    own_rate = float(hotel_df[hotel_df["date"] == target_date]["adr"].iloc[0])

    day_comp = comp_df[comp_df["date"] == target_date].copy()
    day_comp["diff_pct"] = ((day_comp["rate"] - own_rate) / own_rate * 100).round(1)

    rows = [{"hotel": f"Seu hotel ({hotel_info['name']})", "rate": own_rate, "diff_pct": 0.0, "is_own": True}]
    for _, r in day_comp.iterrows():
        rows.append({
            "hotel": r["competitor_name"], "rate": float(r["rate"]),
            "diff_pct": float(r["diff_pct"]), "is_own": False,
        })

    return pd.DataFrame(rows)


def get_top_opportunity_message(hotel_id: int) -> str:
    """Gera a frase-resumo (estilo 'citação') com a maior oportunidade em aberto."""
    recs = run_query(
        """
        SELECT * FROM recommendations
        WHERE hotel_id = :hid AND action = 'aumentar' AND status = 'pendente'
        ORDER BY date LIMIT 1
        """,
        {"hid": hotel_id},
    )
    if not recs:
        return "Sem oportunidades relevantes de ajuste de tarifa nos próximos dias."

    r = recs[0]
    upside_pct = round(((r["suggested_rate_max"] - r["current_rate"]) / r["current_rate"]) * 100)
    return (
        f"Com base nos dados atuais, seu hotel está subprecificado para a demanda "
        f"do dia {r['date']}. Ajustar a tarifa pode aumentar sua receita em até {upside_pct}%."
    )


if __name__ == "__main__":
    # Exemplo: roda o motor para o primeiro hotel cadastrado
    hotels = run_query("SELECT id FROM hotels LIMIT 1")
    if hotels:
        run_engine_for_hotel(hotels[0]["id"])
    else:
        print("Nenhum hotel cadastrado. Rode mock_data_generator.py primeiro.")
