import streamlit as st
import pandas as pd
from db.database import get_error_logs

def render_error_logs_page():
    st.title("🚨 Relatório de Logs de Erros do Sistema")
    st.caption("Visão centralizada de falhas, exceções e rastreamento técnico da aplicação.")

    # Filtros de busca
    col1, col2 = st.columns([1, 3])
    with col1:
        nivel_filtro = st.selectbox("Filtrar por Nível", ["TODOS", "ERROR", "CRITICAL", "WARNING"])
        limite = st.slider("Qtd. Máxima de Registros", 10, 500, 100)

    filter_val = None if nivel_filtro == "TODOS" else nivel_filtro
    df_logs = get_error_logs(limit=limite, level_filter=filter_val)

    if df_logs.empty:
        st.success("Nenhum registro de erro encontrado com os filtros selecionados!")
        return

    # Métricas rápidas
    m1, m2, m3 = st.columns(3)
    m1.metric("Total de Falhas Exibidas", len(df_logs))
    m2.metric("Módulos Afetados", df_logs["module"].nunique())
    m3.metric("Última Ocorrência", pd.to_datetime(df_logs["timestamp"].iloc[0]).strftime("%d/%m/%Y %H:%M"))

    st.markdown("---")
    st.subheader("Registros Recentes")

    # Tabela formatada
    for idx, row in df_logs.iterrows():
        with st.expander(f"🔴 [{row['timestamp']}] {row['module']} — {row['message'][:80]}..."):
            st.write(f"**Nível:** `{row['level']}`")
            st.write(f"**Módulo:** `{row['module']}`")
            st.write(f"**Usuário (ID):** `{row['user_id'] if row['user_id'] else 'Não logado / Sistema'}`")
            st.write(f"**Mensagem Completa:** {row['message']}")
            
            if row['traceback']:
                st.write("**Stack Trace:**")
                st.code(row['traceback'], language="python")

# Executa se chamado diretamente ou importa no app principal
if __name__ == "__main__":
    render_error_logs_page()