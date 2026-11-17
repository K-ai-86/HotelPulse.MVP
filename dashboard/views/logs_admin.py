
# Página para criar o login admin 

import streamlit as st
import pandas as pd
from db.database import run_query

st.markdown("### 🛡️ Monitoramento de Logins e Acessos")
st.caption("Histórico detalhado de tentativas de autenticação registradas no banco de dados.")

# Consulta os últimos 100 registros de login
logs = pd.DataFrame(run_query("""
    SELECT id, username, status, login_time 
    FROM login_logs 
    ORDER BY login_time DESC 
    LIMIT 100
"""))

if logs.empty:
    st.info("Nenhum histórico de acesso encontrado no momento.")
else:
    # Filtro dinâmico por status
    status_opcoes = ["Todos"] + list(logs["status"].unique())
    filtro_status = st.selectbox("Filtrar por Status:", status_opcoes)

    if filtro_status != "Todos":
        logs = logs[logs["status"] == filtro_status]

    st.dataframe(
        logs.rename(columns={
            "id": "ID", 
            "username": "Usuário", 
            "status": "Status do Login", 
            "login_time": "Data/Hora"
        }),
        use_container_width=True
    )