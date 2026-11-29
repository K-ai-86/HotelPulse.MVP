
from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
from datetime import datetime
import numpy as np

st.set_page_config(
    page_title="HotelPulse | Previsão",
    page_icon="🏨",
    layout="wide"
)


# Carregar modelo treinado
PASTA_ATUAL = Path(__file__).resolve().parent
CAMINHO_REGISTROS = PASTA_ATUAL / "registros_previsoes.csv"
CAMINHO_MODELO = PASTA_ATUAL / "modelos" / "hotelpulse_hgb.joblib"

modelo = joblib.load(CAMINHO_MODELO)

# Carregar a base de dados para gerar as opções dos campos
CAMINHO_DADOS = PASTA_ATUAL / "dados" / "hotels.csv"
dados_base = pd.read_csv(CAMINHO_DADOS)

# Preparar opções dinâmicas para as listas
def obter_opcoes(coluna):
    opcoes = (
        dados_base[coluna]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    return sorted(opcoes)

st.title("HotelPulse")
st.subheader("Inteligência Preditiva de Cancelamentos")

st.write(
    "Preencha os dados de uma reserva para estimar "
    "a probabilidade de cancelamento."
)


with st.form("formulario_reserva"):

    with st.expander("1. Dados da hospedagem", expanded=True):

        hotel = st.selectbox(
            "Hotel",
            ["City Hotel", "Resort Hotel"]
        )

        mes = st.selectbox(
            "Mês de chegada",
            ["January", "February", "March", "April",
             "May", "June", "July", "August",
             "September", "October", "November", "December"]
        )

        antecedencia = st.number_input(
            "Antecedência da reserva (dias)",
            min_value=0,
            value=30
        )

        ano = st.number_input(
            "Ano de chegada",
            min_value=2015,
            max_value=2035,
            value=2017
        )

        semana = st.number_input(
            "Semana do ano",
            min_value=1,
            max_value=53,
            value=30
        )

        dia = st.number_input(
            "Dia do mês",
            min_value=1,
            max_value=31,
            value=15
        )

        fim_semana = st.number_input(
            "Noites de fim de semana",
            min_value=0,
            value=1
        )

        dias_semana = st.number_input(
            "Noites durante a semana",
            min_value=0,
            value=2
        )

    with st.expander("2. Dados do hóspede"):

        adultos = st.number_input(
            "Adultos", min_value=0, value=2
        )

        criancas = st.number_input(
            "Crianças", min_value=0, value=0
        )

        bebes = st.number_input(
            "Bebês", min_value=0, value=0
        )

        hospede_repetido = st.selectbox(
            "Hóspede recorrente?",
            [0, 1],
            format_func=lambda x: "Sim" if x == 1 else "Não"
        )

        cancelamentos_anteriores = st.number_input(
            "Cancelamentos anteriores",
            min_value=0,
            value=0
        )

        reservas_anteriores = st.number_input(
            "Reservas anteriores não canceladas",
            min_value=0,
            value=0
        )

    with st.expander("3. Dados comerciais da reserva"):

        adr = st.number_input(
            "Diária média (ADR)",
            min_value=0.0,
            value=100.0,
            step=10.0
        )

        refeicao = st.selectbox(
            "Tipo de refeição",
            obter_opcoes("meal")
        )

        pais = st.selectbox(
            "País do hóspede",
            ["Desconhecido"] + obter_opcoes("country")
        )

        segmento = st.selectbox(
            "Segmento de mercado",
            obter_opcoes("market_segment")
        )

        canal = st.selectbox(
            "Canal de distribuição",
            obter_opcoes("distribution_channel")
        )

        quarto = st.selectbox(
            "Tipo de quarto reservado",
            obter_opcoes("reserved_room_type")
        )

        deposito = st.selectbox(
            "Tipo de depósito",
            obter_opcoes("deposit_type")
        )

        tipo_cliente = st.selectbox(
            "Tipo de cliente",
            obter_opcoes("customer_type")
        )

        agente = st.selectbox(
            "Código do agente",
            ["Desconhecido"] + obter_opcoes("agent")
        )

        empresa = st.selectbox(
            "Código da empresa",
            ["Desconhecido"] + obter_opcoes("company")
        )

    enviar = st.form_submit_button(
        "Analisar reserva",
        type="primary",
        use_container_width=True
    )
if enviar:

    dados_reserva = pd.DataFrame([{
        "lead_time": antecedencia,
        "arrival_date_year": ano,
        "arrival_date_week_number": semana,
        "arrival_date_day_of_month": dia,
        "stays_in_weekend_nights": fim_semana,
        "stays_in_week_nights": dias_semana,
        "adults": adultos,
        "children": criancas,
        "babies": bebes,
        "is_repeated_guest": hospede_repetido,
        "previous_cancellations": cancelamentos_anteriores,
        "previous_bookings_not_canceled": reservas_anteriores,
        "adr": adr,
        "hotel": hotel,
        "arrival_date_month": mes,
        "meal": refeicao,
        "country": pais,
        "market_segment": segmento,
        "distribution_channel": canal,
        "reserved_room_type": quarto,
        "deposit_type": deposito,
        "customer_type": tipo_cliente,
        "agent": agente,
        "company": empresa
    }])

    for coluna in ["country", "agent", "company"]:
        dados_reserva[coluna] = dados_reserva[coluna].replace(
            "Desconhecido",
            np.nan
        )

    previsao = modelo.predict(dados_reserva)[0]
    probabilidades = modelo.predict_proba(dados_reserva)[0]

    indice_cancelamento = list(modelo.classes_).index(1)
    probabilidade = probabilidades[indice_cancelamento] * 100


    registro = dados_reserva.copy()
    registro.insert(
        0,
        "data_hora",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    registro["previsao"] = int(previsao)
    registro["probabilidade_cancelamento"] = round(float(probabilidade), 2)
    registro["experimento"] = 6

    registro.to_csv(
        CAMINHO_REGISTROS,
        mode="a",
        header=not CAMINHO_REGISTROS.exists(),
        index=False,
        encoding="utf-8-sig"
    )

    st.divider()
    st.header("Resultado da análise")

    st.metric(
        "Probabilidade estimada de cancelamento",
        f"{probabilidade:.2f}%"
    )

    if previsao == 1:
        st.error("O modelo prevê: RESERVA COM RISCO DE CANCELAMENTO")
    else:
        st.success("O modelo prevê: RESERVA SEM INDICAÇÃO DE CANCELAMENTO")

# Histórico de previsões
st.divider()
st.header("Histórico de previsões")

if CAMINHO_REGISTROS.exists():
    historico = pd.read_csv(CAMINHO_REGISTROS)

    st.dataframe(
        historico.tail(10).iloc[::-1],
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Ainda não existem previsões registradas.")