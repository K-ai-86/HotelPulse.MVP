# ROTEADOR — HotelPulse MVP
# Configura a página, prepara o banco, realiza o primeiro cadastro administrativo
# e controla login e navegação.

import os
import sys
import streamlit as st

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

st.set_page_config(
    page_title="HotelPulse",
    page_icon="🏨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from shared import load_css
from auth import verify_login, create_user
from db.database import run_query

load_css()

# CSS responsivo para telemóveis
st.markdown("""
    <style>
    @media (max-width: 768px) {
        .main .block-container { padding-left: 0.8rem !important; padding-right: 0.8rem !important; padding-top: 1rem !important; }
        div.stButton > button { width: 100% !important; min-height: 44px !important; margin-bottom: 8px !important; }
        div[data-testid="stMetricValue"] { font-size: 18px !important; }
        .stDataFrame, div[data-testid="stPlotlyChart"] { overflow-x: auto !important; }
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_resource
def ensure_db_seeded():
    from db.database import init_db, run_query
    from ingestion.mock_data_generator import generate_mock_data

    init_db()
    if not run_query("SELECT id FROM hotels LIMIT 1"):
        generate_mock_data(days=21)
    return True

ensure_db_seeded()

# Estado da sessão
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user_info" not in st.session_state:
    st.session_state.user_info = None

# Primeiro acesso: só apresenta o cadastro se ainda não houver administrador.
admins = run_query("SELECT id FROM users WHERE role = :role LIMIT 1", {"role": "admin"})
if not admins:
    st.title("🔐 Configuração inicial do HotelPulse")
    st.info("Ainda não existe um administrador. Crie a primeira conta para proteger e administrar o sistema.")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("first_admin_form"):
            first_username = st.text_input("Usuário do administrador").strip()
            first_password = st.text_input("Crie uma senha", type="password")
            confirm_password = st.text_input("Confirme a senha", type="password")
            submitted = st.form_submit_button("Criar administrador", type="primary", use_container_width=True)

            if submitted:
                if not first_username or not first_password or not confirm_password:
                    st.error("Preencha todos os campos.")
                elif len(first_username) < 3:
                    st.error("O usuário precisa ter pelo menos 3 caracteres.")
                elif first_password != confirm_password:
                    st.error("As senhas não conferem.")
                elif len(first_password) < 12:
                    st.error("Use uma senha com pelo menos 12 caracteres.")
                else:
                    # Reconsulta antes de criar para evitar cadastro duplicado.
                    admins_now = run_query("SELECT id FROM users WHERE role = :role LIMIT 1", {"role": "admin"})
                    if admins_now:
                        st.error("Um administrador já foi criado. Atualize a página e faça login.")
                    else:
                        try:
                            create_user(username=first_username, password=first_password, role="admin", hotel_id=None)
                            st.success("Administrador criado. Agora entre com seu usuário e senha.")
                            st.rerun()
                        except Exception:
                            st.error("Não foi possível criar o administrador. Verifique se o usuário já existe e tente novamente.")
    st.stop()

# Tela normal de login
if not st.session_state.authenticated:
    st.title("🔐 HotelPulse — Acesso ao Sistema")
    st.caption("Insira as suas credenciais para gerir o seu hotel.")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username_input = st.text_input("Usuário").strip()
            password_input = st.text_input("Senha", type="password")
            btn_login = st.form_submit_button("Entrar", type="primary", use_container_width=True)

            if btn_login:
                user = verify_login(username_input, password_input)
                if user:
                    st.session_state.authenticated = True
                    st.session_state.user_info = user
                    st.success("Login efetuado com sucesso!")
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
    st.stop()

# Logout
with st.sidebar:
    u_info = st.session_state.user_info
    st.write(f"👤 Logado como: **{u_info['username']}** ({u_info['role']})")
    if st.button("🚪 Sair / Logout", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user_info = None
        st.rerun()

# Navegação
pages = [
    st.Page("views/relatorios.py", title="Relatórios", icon="📄", default=True),
    st.Page("views/cadastro.py", title="Cadastro de dados", icon="📝"),
]

if st.session_state.user_info.get("role") == "admin":
    pages.append(st.Page("views/usuarios_admin.py", title="Usuários", icon="👤"))
    pages.append(st.Page("views/logs_admin.py", title="Logs de Acesso", icon="🛡️"))
    pages.append(st.Page("views/logs_relatorio.py", title="Logs de Erros", icon="🚨"))

pg = st.navigation(pages)
pg.run()
