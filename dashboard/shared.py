"""
Código compartilhado entre todas as páginas do app (CSS, seleção de
hotel na sidebar, função de renderização de HTML customizado).

Importante: com st.navigation(), só o código do arquivo da página ATIVA
roda a cada troca de tela. Qualquer coisa que precise rodar em toda
navegação (CSS, sidebar) precisa estar aqui, não dentro de views/*.py.
"""

import os
from html import escape as _escape_html

import streamlit as st

from db.database import run_query


def esc(value) -> str:
    """
    Escapa caracteres especiais de HTML (<, >, &, aspas) em qualquer
    texto que veio de um formulário (nome de hotel, concorrente,
    evento, grupo) antes de colocar dentro de HTML customizado.

    Por quê: sem isso, alguém poderia cadastrar um "concorrente" com
    algo como <script>...</script> no nome, e esse código rodaria no
    navegador de qualquer pessoa que visse o dashboard depois — essa
    falha se chama Stored XSS (Cross-Site Scripting). esc() neutraliza
    isso transformando esses caracteres em texto literal, sem executar.

    Regra prática: use esc() em qualquer valor de banco que veio
    originalmente de um campo digitável, sempre que ele for entrar
    dentro de html() ou de st.markdown(..., unsafe_allow_html=True).
    """
    return _escape_html(str(value), quote=True)


def load_css():
    css_path = os.path.join(os.path.dirname(__file__), "styles.css")
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def html(content: str):
    """
    Renderiza HTML customizado via st.markdown, "achatando" a string
    antes de enviar — evita que o Markdown do Streamlit interprete
    texto indentado como bloco de código. Sempre use esta função (não
    st.markdown diretamente) para injetar HTML/CSS customizado.
    """
    flat = " ".join(line.strip() for line in content.strip().splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def select_hotel():
    """
    Mostra o seletor de hotel na sidebar e retorna (hotel_id, hotel_city).
    Chame isso no topo de qualquer página que precise saber qual hotel
    está selecionado.
    """
    hotels = run_query("SELECT id, name, city FROM hotels ORDER BY name")
    if not hotels:
        st.sidebar.warning("Nenhum hotel cadastrado. Rode `python main.py` primeiro.")
        st.stop()

    hotel_options = {h["name"]: h["id"] for h in hotels}
    selected_label = st.sidebar.selectbox("Hotel", list(hotel_options.keys()))
    hotel_id = hotel_options[selected_label]
    hotel_city = [h["city"] for h in hotels if h["id"] == hotel_id][0]

    st.sidebar.markdown(
        f"""<div class="hp-hotel-card">
            <span style="font-size:1.3rem;">🏨</span>
            <div>
                <div class="hp-hotel-name">{esc(selected_label)}</div>
                <div class="hp-hotel-city">{esc(hotel_city)}</div>
            </div>
        </div>""".replace("\n", " "),
        unsafe_allow_html=True,
    )

    return hotel_id, hotel_city
