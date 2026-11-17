

# Página para acrescentar usuários


import streamlit as st
import pandas as pd
from db.database import run_query
from dashboard.auth import create_user

st.markdown("### 👥 Gerenciamento de Usuários")
st.caption("Cadastre novos usuários do sistema e gerencie as permissões de acesso.")

tab1, tab2 = st.tabs(["➕ Novo Usuário", "📋 Usuários Cadastrados"])

# ---- ABA 1: Formulário de Cadastro ----
with tab1:
    with st.form("form_novo_usuario", clear_on_submit=True):
        col1, col2 = st.columns(2)
        username = col1.text_input("Nome de Usuário").strip()
        role = col2.selectbox("Perfil / Função", ["hotel", "admin"])
        
        col3, col4 = st.columns(2)
        password = col3.text_input("Senha", type="password")
        confirm_password = col4.text_input("Confirmar Senha", type="password")
        
        btn_cadastrar = st.form_submit_button("Cadastrar Usuário", type="primary")
        
        if btn_cadastrar:
            if not username or not password:
                st.error("Preencha todos os campos obrigatórios.")
            elif password != confirm_password:
                st.error("As senhas não conferem.")
            elif len(password) < 8:
                st.error("A senha precisa ter pelo menos 8 caracteres.")
            else:
                try:
                    create_user(username=username, password=password, role=role)
                    st.success(f"✅ Usuário **{username}** criado com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Não foi possível criar o usuário. Detalhe: {e}")

# ---- ABA 2: Tabela de Usuários ----
with tab2:
    usuarios = pd.DataFrame(run_query("""
        SELECT id, username, role, created_at 
        FROM users 
        ORDER BY id DESC
    """))
    
    if usuarios.empty:
        st.info("Nenhum usuário cadastrado.")
    else:
        st.dataframe(
            usuarios.rename(columns={
                "id": "ID", 
                "username": "Usuário", 
                "role": "Perfil", 
                "created_at": "Data de Criação"
            }),
            use_container_width=True
        )