"""
DASHBOARD — HotelPulse MVP (visual estilo "produto")

A sidebar foi simplificada por pedido: só logo + item único
"Relatórios" + seletor de hotel. Todo o conteúdo (métricas,
gráficos, recomendações) fica nesta única tela.

Rodar com:
    streamlit run dashboard/app.py
"""

"""
DASHBOARD — HotelPulse MVP (visual estilo "produto" com abas internas)
"""

import sys
import os
from datetime import date

import pandas as pd
import streamlit as st
import plotly.graph_objects as go

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from db.database import run_query
from engine.revenue_engine import (
    load_hotel_data,
    load_competitor_data,
    compute_dashboard_summary,
    compute_competitive_position,
    get_top_opportunity_message,
    get_metrics_for_date,
)
from dashboard.shared import html, esc, select_hotel

# Seleção do hotel ativo
hotel_id, hotel_city = select_hotel()

# =========================================================
# CARREGA DADOS
# =========================================================
summary = compute_dashboard_summary(hotel_id)
daily = load_hotel_data(hotel_id)
comp_df = load_competitor_data(hotel_id)

# Busca somente recomendações efetivamente gravadas pelo motor no banco.
# Não criamos projeções artificiais: se não houver recomendações,
# a tela informa isso claramente ao usuário.
recs_raw = run_query("""
    SELECT id, date, current_rate, action, suggested_rate_min, suggested_rate_max,
           occupancy_pct, demand_level, message
    FROM recommendations
    WHERE hotel_id = :h_id AND status = 'pendente'
    ORDER BY date ASC
""", {"h_id": hotel_id})

recs = pd.DataFrame(recs_raw) if recs_raw else pd.DataFrame(
    columns=[
        "id", "date", "current_rate", "action", "suggested_rate_min",
        "suggested_rate_max", "occupancy_pct", "demand_level", "message"
    ]
)

events = run_query(
    "SELECT * FROM demand_events WHERE city = :city AND date >= :today ORDER BY date LIMIT 6",
    {"city": hotel_city, "today": date.today().isoformat()},
)

if daily.empty:
    st.info("Sem dados para este hotel ainda. Rode `python main.py`.")
    st.stop()


def fmt_delta(value):
    sign = "↑" if value >= 0 else "↓"
    cls = "positive" if value >= 0 else "negative"
    return f'<span class="hp-metric-delta {cls}">{sign} {abs(value):.0f}%</span>'


# =========================================================
# CABEÇALHO
# =========================================================
col_title, col_date = st.columns([3, 1])
with col_title:
    st.markdown("### Olá! 👋")
    st.caption("Aqui está o resumo da performance do seu hotel e as principais oportunidades para aumentar sua receita.")
with col_date:
    min_date = pd.to_datetime(daily["date"]).min().date()
    max_date = pd.to_datetime(daily["date"]).max().date()

    data_selecionada = st.date_input(
        "Ver dados do dia", value=max_date, min_value=min_date, max_value=max_date,
    )

dia = get_metrics_for_date(hotel_id, str(data_selecionada))

if dia and not dia["is_exact"]:
    st.caption(f"⚠ Sem dado para {data_selecionada} — mostrando o dia disponível mais próximo: {dia['date_used']}.")

# =========================================================
# CARDS DE MÉTRICA (Ficam visíveis e fixos no topo)
# =========================================================
c1, c2, c3, c4 = st.columns(4)

metric_cards = [
    (c1, "🛏️", "Ocupação", f"{dia['occupancy_pct']:.0f}%", dia["occupancy_delta"],
     "vs. dia anterior", "var(--hp-green-bg)", "var(--hp-green)", min(dia["occupancy_pct"], 100)),
    (c2, "🗄️", "ADR (Diária Média)", f"R$ {dia['adr']:.0f}", dia["adr_delta"],
     "vs. dia anterior", "var(--hp-blue-bg)", "var(--hp-blue)", min(dia["adr"] / 4, 100)),
    (c3, "📊", "RevPAR", f"R$ {dia['revpar']:.0f}", dia["revpar_delta"],
     "vs. dia anterior", "var(--hp-purple-bg)", "var(--hp-purple)", min(dia["revpar"] / 3, 100)),
    (c4, "🛌", "Quartos Disponíveis", f"{dia['rooms_available']}",
     None, f"de {dia['total_rooms']}", "var(--hp-orange-bg)", "var(--hp-orange)",
     (dia["rooms_available"] / dia["total_rooms"]) * 100),
]

for col, icon, label, value, delta, sub, icon_bg, bar_color, progress in metric_cards:
    delta_html = fmt_delta(delta) if delta is not None else ""
    with col:
        html(f"""
            <div class="hp-metric-card">
                <div class="hp-metric-header">
                    <span class="hp-metric-icon" style="background:{icon_bg};">{icon}</span>
                    {label}
                </div>
                <div>
                    <span class="hp-metric-value">{value}</span>{delta_html}
                </div>
                <div class="hp-metric-sub">{sub}</div>
                <div class="hp-progress-track">
                    <div class="hp-progress-fill" style="width:{progress:.0f}%; background:{bar_color};"></div>
                </div>
            </div>
        """)

html("<div style='margin-top:1.2rem;'></div>")

# =========================================================
# ABAS INTERNAS DO DASHBOARD (Limpeza Visual)
# =========================================================
aba_principal, aba_concorrencia, aba_eventos = st.tabs([
    "📈 Desempenho & Recomendações", 
    "🏢 Concorrência & Mercado", 
    "📅 Demanda & Eventos"
])

# --- ABA 1: DESEMPENHO & RECOMENDAÇÕES ---
with aba_principal:
    col_chart, col_reco = st.columns([1.6, 1.2])

    with col_chart:
        html("""<div class="hp-panel"><div class="hp-panel-title">Evolução da Ocupação, ADR e RevPAR</div>
            <div class="hp-panel-subtitle">Últimos dias disponíveis</div>""")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["occupancy_pct"], name="Ocupação (%)",
                                    line=dict(color="#10b981", width=2), yaxis="y1"))
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["adr"], name="ADR (R$)",
                                    line=dict(color="#3b82f6", width=2), yaxis="y2"))
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["revpar"], name="RevPAR (R$)",
                                    line=dict(color="#8b5cf6", width=2), yaxis="y2"))
        fig.update_layout(
            height=320, margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            yaxis=dict(title="Ocupação (%)", range=[0, 100]),
            yaxis2=dict(title="R$", overlaying="y", side="right"),
            plot_bgcolor="white", paper_bgcolor="white",
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        html("</div>")

    with col_reco:
        # Exibe a recomendação do motor para a data efetivamente selecionada.
        # Não inventa uma faixa de aumento quando o motor recomendou manter
        # ou promover, nem quando não existe recomendação cadastrada.
        rec_do_dia = pd.DataFrame()
        if not recs.empty:
            rec_do_dia = recs[recs["date"].astype(str) == str(dia["date_used"])]

        if rec_do_dia.empty:
            html(f"""
                <div class="hp-reco-card">
                    <div class="hp-panel-title">💡 Recomendação de tarifa</div>
                    <div class="hp-checklist-item" style="margin-top:8px;">
                        Não há recomendação registrada para {esc(dia['date_used'])}.
                    </div>
                    <div class="hp-checklist-item">
                        Execute o motor de Revenue Management para gerar recomendações.
                    </div>
                </div>
            """)
        else:
            r = rec_do_dia.iloc[0]
            acao = str(r["action"]).lower()
            nomes_acoes = {
                "aumentar": "Aumentar tarifa",
                "promover": "Criar promoção",
                "manter": "Manter tarifa",
            }
            rotulo = nomes_acoes.get(acao, "Analisar tarifa")
            tarifa_min = float(r["suggested_rate_min"])
            tarifa_max = float(r["suggested_rate_max"])
            if acao == "aumentar":
                titulo_sugestao = "↑ Faixa sugerida para aumento"
            elif acao == "promover":
                titulo_sugestao = "↓ Faixa sugerida para promoção"
            else:
                titulo_sugestao = "→ Tarifa recomendada"

            html(f"""
                <div class="hp-reco-card">
                    <div class="hp-panel-title">💡 Recomendação para {esc(dia['date_used'])}
                        <span class="hp-badge {esc(acao)}" style="margin-left:6px;">{esc(rotulo)}</span>
                    </div>
                    <div class="hp-reco-highlight" style="margin:10px 0;">
                        <div class="label">{esc(titulo_sugestao)}</div>
                        <div class="value">R$ {tarifa_min:.2f} – R$ {tarifa_max:.2f}</div>
                    </div>
                    <div class="hp-checklist-item">Ocupação considerada: {float(r['occupancy_pct']):.1f}%</div>
                    <div class="hp-checklist-item">Tarifa atual: R$ {float(r['current_rate']):.2f}</div>
                    <div class="hp-checklist-item">Nível de demanda: {esc(r['demand_level'])}</div>
                </div>
            """)

    html("<div style='margin-top:1.2rem;'></div>")
    
    # Tabela inferior de recomendações
    html("""<div class="hp-panel"><div class="hp-panel-title">🧾 Recomendações de Tarifas</div>
        <div class="hp-panel-subtitle">Sugestões para os próximos dias</div>""")
    if recs.empty:
        st.caption("Nenhuma recomendação gerada ainda.")
    else:
        rows_html = ""
        for _, r in recs.sort_values("date").head(7).iterrows():
            badge = r["action"]
            rows_html += (
                f'<tr><td>{r["date"]}</td>'
                f'<td>{r["occupancy_pct"]:.0f}%</td>'
                f'<td>R$ {r["current_rate"]:.0f}</td>'
                f'<td>R$ {r["suggested_rate_min"]:.0f} – {r["suggested_rate_max"]:.0f}</td>'
                f'<td><span class="hp-badge {badge}">{badge.capitalize()}</span></td></tr>'
            )
        html(
            f'<table class="hp-table">'
            f'<tr><th>Data</th><th>Ocupação</th><th>Tarifa Atual</th><th>Tarifa Sugerida</th><th>Ação</th></tr>'
            f'{rows_html}</table>'
        )
    html("</div>")


# --- ABA 2: CONCORRÊNCIA & MERCADO ---
with aba_concorrencia:
    pos_df = compute_competitive_position(hotel_id, on_date=dia["date_used"])
    col_pos_tbl, col_pos_bar = st.columns(2)
    
    with col_pos_tbl:
        html("""<div class="hp-panel"><div class="hp-panel-title">Posição Competitiva</div>
            <div class="hp-panel-subtitle">Sua tarifa vs. concorrentes (última data)</div>""")
        if pos_df.empty:
            st.caption("Sem dados de concorrência suficientes ainda.")
        else:
            rows_html = ""
            colors = ["#10b981", "#3b82f6", "#f97316", "#ef4444", "#a855f7"]
            for i, r in pos_df.iterrows():
                color = "#0f172a" if r["is_own"] else colors[i % len(colors)]
                diff_color = "#047857" if r["diff_pct"] >= 0 else "#b91c1c"
                diff_sign = "+" if r["diff_pct"] >= 0 else ""
                rows_html += (
                    f'<tr><td><span class="hp-dot" style="background:{color};"></span>{esc(r["hotel"])}</td>'
                    f'<td>R$ {r["rate"]:.0f}</td>'
                    f'<td style="color:{diff_color}; font-weight:600;">{diff_sign}{r["diff_pct"]:.0f}%</td></tr>'
                )
            html(
                f'<table class="hp-table">'
                f'<tr><th>Hotel</th><th>Tarifa</th><th>Diferença</th></tr>'
                f'{rows_html}</table>'
            )
        html("</div>")

    with col_pos_bar:
        html("""<div class="hp-panel"><div class="hp-panel-title">📊 Comparativo de Tarifas</div>
            <div class="hp-panel-subtitle">Última data disponível</div>""")
        if pos_df.empty:
            st.caption("Sem dados de concorrência suficientes ainda.")
        else:
            bar_colors = ["#0f172a" if own else "#cbd5e1" for own in pos_df["is_own"]]
            fig_bar = go.Figure(go.Bar(
                x=pos_df["hotel"].str.replace(r"Seu hotel \(.*\)", "Seu hotel", regex=True),
                y=pos_df["rate"], marker_color=bar_colors,
                text=pos_df["rate"].apply(lambda v: f"R$ {v:.0f}"), textposition="outside",
            ))
            fig_bar.update_layout(
                height=260, margin=dict(l=10, r=10, t=20, b=10),
                plot_bgcolor="white", paper_bgcolor="white", showlegend=False,
            )
            st.plotly_chart(fig_bar, width="stretch", config={"displayModeBar": False})
        html("</div>")


# --- ABA 3: DEMANDA & EVENTOS ---
with aba_eventos:
    col_ev_list, col_perf_sum = st.columns(2)
    
    with col_ev_list:
        html("""<div class="hp-panel"><div class="hp-panel-title">📅 Demanda e Eventos</div>
            <div class="hp-panel-subtitle">Próximos dias de alta demanda em Teresina</div>""")
        if not events:
            st.caption("Nenhum evento cadastrado ainda.")
        else:
            for e in events:
                badge_class = e["demand_impact"]
                html(f"""
                    <div style="display:flex; align-items:center; gap:10px; margin-bottom:10px;">
                        <span style="font-size:0.85rem; color:#64748b; width:70px;">{e['date'][5:]}</span>
                        <span class="hp-badge {badge_class}">{e['demand_impact'].capitalize()}</span>
                        <span style="font-size:0.9rem;">{esc(e['name'])}</span>
                    </div>
                """)
        html("</div>")

    with col_perf_sum:
        html("""<div class="hp-panel"><div class="hp-panel-title">📈 Resumo de Desempenho do Período</div>
            <div class="hp-panel-subtitle">Acumulado</div>""")
        revenue_fmt = f"{summary['revenue_total']:,.0f}".replace(",", ".")
        html(f"""
            <div style="display: flex; justify-content: space-between; margin-bottom:12px;">
                <div><div class="hp-metric-sub">Receita Total</div><div class="hp-metric-value" style="font-size:1.2rem;">R$ {revenue_fmt}</div></div>
                <div><div class="hp-metric-sub">Diárias Vendidas</div><div class="hp-metric-value" style="font-size:1.2rem;">{summary['rooms_sold_total']}</div></div>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <div><div class="hp-metric-sub">Ocupação Média</div><div class="hp-metric-value" style="font-size:1.2rem;">{summary['occupancy_month_avg']:.0f}%</div></div>
                <div><div class="hp-metric-sub">Diária Média (ADR)</div><div class="hp-metric-value" style="font-size:1.2rem;">R$ {summary['adr_month_avg']:.0f}</div></div>
            </div>
        """)
        html("</div>")