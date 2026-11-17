import sys
import traceback
from db.database import save_system_log
import streamlit as st

def log_exception(module_name: str, e: Exception):
    """Captura o erro atual e salva no banco de dados com stack trace."""
    exc_type, exc_value, exc_tb = sys.exc_info()
    tb_str = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    
    user_id = st.session_state.get("user_id", None)
    save_system_log(
        level="ERROR",
        module=module_name,
        message=str(e),
        traceback_str=tb_str,
        user_id=user_id
    )
    st.error("Ocorreu um erro inesperado ao processar a requisição. O evento foi registrado para análise da equipe técnica.")