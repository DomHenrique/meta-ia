"""
Componentes reutilizáveis do Dashboard
"""

import streamlit as st
import time
from typing import Dict, Any

def update_last_activity():
    """Atualiza o timestamp da última atividade do usuário"""
    st.session_state.last_activity = time.time()

def is_session_expired():
    """Verifica se a sessão expirou devido à inatividade"""
    if 'last_activity' not in st.session_state:
        st.session_state.last_activity = time.time()
        return False
    
    current_time = time.time()
    last_activity = st.session_state.last_activity
    elapsed_time = (current_time - last_activity) / 60  # Converter para minutos
    
    # Tempo de expiração definido em app.py
    from ..app import SESSION_TIMEOUT_MINUTES
    return elapsed_time > SESSION_TIMEOUT_MINUTES

def get_remaining_session_time():
    """Retorna o tempo restante da sessão em minutos"""
    if 'last_activity' not in st.session_state:
        st.session_state.last_activity = time.time()
    
    current_time = time.time()
    last_activity = st.session_state.last_activity
    elapsed_time = (current_time - last_activity) / 60  # Converter para minutos
    
    # Tempo de expiração definido em app.py
    from ..app import SESSION_TIMEOUT_MINUTES
    remaining_time = SESSION_TIMEOUT_MINUTES - elapsed_time
    
    return max(0, remaining_time)

def show_session_warning(remaining_time):
    """Mostra um aviso sobre o tempo restante da sessão"""
    # Tempo de aviso definido em app.py
    from ..app import SESSION_WARNING_MINUTES
    
    if remaining_time <= SESSION_WARNING_MINUTES:
        st.warning(
            f"⏰ Sua sessão expirará em {int(remaining_time * 60)} segundos. "
            "Para continuar trabalhando, faça uma ação na página."
        )

def handle_session_timeout():
    """Lida com o timeout da sessão"""
    st.error("🔒 Sua sessão expirou devido à inatividade.")
    st.info("Por favor, faça login novamente para continuar.")
    
    # Limpar a sessão
    if 'jwt_token' in st.session_state:
        del st.session_state.jwt_token
    if 'authenticated' in st.session_state:
        del st.session_state.authenticated
    if 'username' in st.session_state:
        del st.session_state.username
    if 'user_id' in st.session_state:
        del st.session_state.user_id
    if 'user_role' in st.session_state:
        del st.session_state.user_role
    if 'last_activity' in st.session_state:
        del st.session_state.last_activity
    
    # Forçar reexecução para voltar à página de login
    st.rerun()