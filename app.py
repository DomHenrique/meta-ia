"""
Meta Ads Campaign Analyzer - Main Streamlit Application
Aplicação principal para visualização e análise de campanhas Meta Ads
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
from typing import Dict, List, Optional
import json
import logging
import time

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Importações locais
from src.auth.jwt_auth import JWTAuth
from src.auth.user_manager import UserManager
from src.database.db_manager import DatabaseManager
from src.api.meta_ads_api import MetaAdsAPI
from src.utils.data_processor import DataProcessor
from src.utils.email_manager import EmailManager
from src.config.settings import Settings
from src.dashboard.dashboard_page import show_dashboard
from src.dashboard.campaigns_page import show_campaigns
from src.dashboard.detailed_analysis_page import show_detailed_analysis
from src.dashboard.chat_assistant_page import show_chat_assistant
from src.dashboard.settings_page import show_settings

# Importações para agentes LangGraph
from src.agents.interface import LangGraphChatInterface

# Configuração da página
st.set_page_config(
    page_title="Meta Ads Campaign Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constantes para controle de sessão
SESSION_TIMEOUT_MINUTES = 30  # Tempo de inatividade antes de expirar a sessão
SESSION_WARNING_MINUTES = 5    # Tempo antes do fim da sessão para mostrar aviso

# Inicialização de componentes
@st.cache_resource
def init_components():
    """Inicializa componentes principais da aplicação"""
    settings = Settings()
    db_manager = DatabaseManager(settings.DATABASE_URL)
    # Criar tabelas necessárias (pode falhar se não houver conexão com BD)
    try:
        db_manager.create_tables()
    except:
        pass  # Continuar mesmo se não conseguir criar tabelas
    email_manager = EmailManager(settings)
    user_manager = UserManager(db_manager, email_manager)
    jwt_auth = JWTAuth(settings.JWT_SECRET_KEY, user_manager=user_manager)
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN, settings.META_SELECTED_ACCOUNT_ID)
    # Inicializar interface de agentes LangGraph
    langgraph_chat = LangGraphChatInterface(meta_api, db_manager)
    data_processor = DataProcessor()
    
    # Definir informações da sessão no webhook, se o usuário estiver autenticado
    if st.session_state.get('authenticated', False) and st.session_state.get('username'):
        # Buscar informações completas do usuário
        user_info = None
        if jwt_auth.user_manager:
            user_info = jwt_auth.user_manager.get_user_by_username(st.session_state.get('username'))
        
        session_info = {
            "user_id": user_info.get('id') if user_info else None,
            "username": st.session_state.get('username'),
            "role": user_info.get('role', 'user') if user_info else 'user',
            "login_time": time.time()
        }
        # Removed webhook_chat.set_session_info(session_info) as webhook functionality is no longer needed
    
    return {
        'settings': settings,
        'db_manager': db_manager,
        'user_manager': user_manager,
        'email_manager': email_manager,
        'jwt_auth': jwt_auth,
        'meta_api': meta_api,
        'langgraph_chat': langgraph_chat,
        'data_processor': data_processor
    }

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
    
    return elapsed_time > SESSION_TIMEOUT_MINUTES

def get_remaining_session_time():
    """Retorna o tempo restante da sessão em minutos"""
    if 'last_activity' not in st.session_state:
        st.session_state.last_activity = time.time()
    
    current_time = time.time()
    last_activity = st.session_state.last_activity
    elapsed_time = (current_time - last_activity) / 60  # Converter para minutos
    remaining_time = SESSION_TIMEOUT_MINUTES - elapsed_time
    
    return max(0, remaining_time)

def show_session_warning(remaining_time):
    """Mostra um aviso sobre o tempo restante da sessão"""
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



def load_css(file_name):
    """Carrega um arquivo CSS para o Streamlit"""
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

def main():
    """Função principal da aplicação"""
    components = init_components()
    
    # Carregar CSS global
    load_css("src/styles/style.css")
    
    # Sidebar para navegação
    st.sidebar.title("🚀 Meta Ads Analyzer")
    
    # Verificação de autenticação
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    # Verificar se a sessão expirou devido à inatividade
    if st.session_state.authenticated and is_session_expired():
        handle_session_timeout()
        return
    
    # Atualizar timestamp de última atividade (a cada carregamento da página)
    if st.session_state.authenticated:
        update_last_activity()
    
    if not st.session_state.authenticated:
        show_login_page(components['jwt_auth'])
        return
    
    # Mostrar aviso de tempo restante da sessão
    remaining_time = get_remaining_session_time()
    show_session_warning(remaining_time)
    
    # Menu principal
    page = st.sidebar.selectbox(
        "Navegação",
        ["Dashboard", "Análise Detalhada", "Chat Assistant", "Configurações"]
    )
    
    # Adicionar link para registro na sidebar
   
    
    # Verificar se deve mostrar a página de registro
    if st.session_state.get('show_registration', False):
        show_registration_page(components['user_manager'])
        return
    
    # Verificar se foi fornecido um token de redefinição de senha
    query_params = st.query_params
    if 'token' in query_params and 'verify-email' in st.session_state:
        show_email_verification_page(components['user_manager'], query_params['token'])
        return
    elif 'token' in query_params:
        show_password_reset_page(components['user_manager'], query_params['token'])
        return
    
    # Roteamento de páginas
    if page == "Dashboard":
        show_dashboard(components)
  
    elif page == "Análise Detalhada":
        show_detailed_analysis(components)
    elif page == "Chat Assistant":
        show_chat_assistant(components)
    elif page == "Configurações":
        show_settings(components)

def show_login_page(jwt_auth: JWTAuth):
    """Página de login"""
    st.title("🔐 Login - Meta Ads Analyzer")
    
    # Tabs para login e recuperação de senha
    login_tab, forgot_tab = st.tabs(["Login", "Esqueceu a senha?"])
    
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Usuário")
            password = st.text_input("Senha", type="password")
            submit = st.form_submit_button("Entrar")
            
            if submit:
                # Verificar se o usuário existe e se o email foi verificado
                user_manager = jwt_auth.user_manager
                if user_manager:
                    user = user_manager.get_user_by_username(username)
                    if user and not user.get('email_verified'):
                        st.error("🔒 Sua conta ainda não foi ativada. Verifique seu email para o link de verificação.")
                        st.session_state['verify-email'] = True
                    elif jwt_auth.authenticate_user(username, password):
                        st.session_state.authenticated = True
                        st.session_state.username = username
                        st.session_state.last_activity = time.time()  # Inicializar timestamp de atividade
                        
                        # Obter informações do usuário para a sessão
                        current_user = jwt_auth.get_current_user()
                        if current_user:
                            # Buscar informações completas do usuário
                            user_info = jwt_auth.user_manager.get_user_by_username(current_user) if jwt_auth.user_manager else None
                            if user_info:
                                st.session_state.user_id = user_info.get('id')
                                st.session_state.user_role = user_info.get('role', 'user')
                                
                                # Definir informações da sessão no webhook
                                session_info = {
                                    "user_id": user_info.get('id'),
                                    "username": username,
                                    "role": user_info.get('role', 'user'),
                                    "login_time": time.time()
                                }
                                # As informações da sessão serão definidas quando os componentes forem inicializados
                            else:
                                # Valores padrão caso não consiga obter informações do usuário
                                st.session_state.user_role = 'user'
                        
                        st.success("Login realizado com sucesso!")
                        st.rerun()
                    else:
                        st.error("Credenciais inválidas!")
                else:
                    # Fallback para autenticação padrão
                    if jwt_auth.authenticate_user(username, password):
                        st.session_state.authenticated = True
                        st.session_state.username = username
                        st.success("Login realizado com sucesso!")
                        st.rerun()
                    else:
                        st.error("Credenciais inválidas!")
    
    with forgot_tab:
        st.subheader("Redefinir sua senha")
        st.write("Informe seu email para receber instruções de redefinição de senha.")
        
        with st.form("forgot_password_form"):
            email = st.text_input("Email")
            submit = st.form_submit_button("Enviar instruções")
            
            if submit:
                if not email:
                    st.error("Por favor, informe seu email")
                else:
                    # Enviar email de redefinição (user_manager está no jwt_auth)
                    if jwt_auth.user_manager and jwt_auth.user_manager.send_password_reset_email(email):
                        st.success("Instruções enviadas para seu email. Verifique sua caixa de entrada.")
                    else:
                        st.error("Erro ao enviar email. Tente novamente mais tarde.")

def show_registration_page(user_manager: UserManager):
    """Página de registro de novos usuários"""
    # Atualizar atividade do usuário (mesmo na página de registro)
    update_last_activity()
    
    st.title("📝 Registro de Novo Usuário")
    
    # Botão para voltar ao login
    if st.button("⬅️ Voltar ao Login"):
        st.session_state.show_registration = False
        st.rerun()
    
    # Mostrar domínios permitidos, se houver
    allowed_domains = user_manager.get_allowed_domains()
    if allowed_domains:
        st.info(f"💡 Domínios permitidos para registro: {', '.join(allowed_domains)}")
    
    with st.form("registration_form"):
        st.subheader("Criar Nova Conta")
        
        username = st.text_input("Nome de Usuário", max_chars=50)
        email = st.text_input("Email", max_chars=100)
        password = st.text_input("Senha", type="password", max_chars=100)
        confirm_password = st.text_input("Confirmar Senha", type="password", max_chars=100)
        
        submit = st.form_submit_button("Registrar")
        
        if submit:
            # Validações
            if not username:
                st.error("Por favor, informe um nome de usuário")
            elif not email:
                st.error("Por favor, informe um email")
            elif not user_manager.is_domain_allowed(email):
                if allowed_domains:
                    st.error(f"Domínio de email não permitido. Domínios permitidos: {', '.join(allowed_domains)}")
                else:
                    st.error("Domínio de email não permitido.")
            elif not password:
                st.error("Por favor, informe uma senha")
            elif len(password) < 6:
                st.error("A senha deve ter pelo menos 6 caracteres")
            elif password != confirm_password:
                st.error("As senhas não coincidem")
            else:
                # Tentar criar o usuário
                if user_manager.create_user(username, email, password):
                    st.success("✅ Usuário criado com sucesso!")
                    st.info("📧 Um email de verificação foi enviado. Verifique sua caixa de entrada para ativar sua conta.")
                    # Opcional: voltar automaticamente ao login após 3 segundos
                    # st.session_state.show_registration = False
                    # st.rerun()
                else:
                    st.error("❌ Erro ao criar usuário. Nome de usuário ou email já podem estar em uso, ou domínio não permitido.")

def show_password_reset_page(user_manager: UserManager, token: str):
    """Página de redefinição de senha"""
    # Atualizar atividade do usuário
    update_last_activity()
    
    st.title("🔄 Redefinir Senha")
    
    # Validar token
    token_data = user_manager.validate_reset_token(token)
    if not token_data:
        st.error("Token inválido ou expirado. Solicite um novo link de redefinição de senha.")
        if st.button("Voltar ao Login"):
            st.query_params = {}
            st.rerun()
        return
    
    st.write(f"Olá {token_data.get('username', 'usuário')}, defina uma nova senha para sua conta.")
    
    with st.form("reset_password_form"):
        new_password = st.text_input("Nova Senha", type="password", max_chars=100)
        confirm_password = st.text_input("Confirmar Nova Senha", type="password", max_chars=100)
        submit = st.form_submit_button("Redefinir Senha")
        
        if submit:
            # Validações
            if not new_password:
                st.error("Por favor, informe uma nova senha")
            elif len(new_password) < 6:
                st.error("A senha deve ter pelo menos 6 caracteres")
            elif new_password != confirm_password:
                st.error("As senhas não coincidem")
            else:
                # Redefinir senha
                if user_manager.reset_password(token, new_password):
                    st.success("✅ Senha redefinida com sucesso!")
                    st.info("Você pode agora fazer login com sua nova senha.")
                    if st.button("Ir para Login"):
                        st.query_params = {}
                        st.rerun()
                else:
                    st.error("❌ Erro ao redefinir senha. O token pode ter expirado.")

def show_email_verification_page(user_manager: UserManager, token: str):
    """Página de verificação de email"""
    # Atualizar atividade do usuário
    update_last_activity()
    
    st.title("✅ Verificação de Email")
    
    # Validar token
    token_data = user_manager.validate_verification_token(token)
    if not token_data:
        st.error("Token inválido ou expirado. Solicite um novo link de verificação.")
        if st.button("Voltar ao Login"):
            st.session_state.pop('verify-email', None)
            st.query_params = {}
            st.rerun()
        return
    
    st.write(f"Olá {token_data.get('username', 'usuário')}, estamos verificando seu email.")
    
    # Verificar email
    if user_manager.verify_email(token):
        st.success("✅ Email verificado com sucesso!")
        st.info("Sua conta foi ativada. Você pode agora fazer login.")
        if st.button("Ir para Login"):
            st.session_state.pop('verify-email', None)
            st.query_params = {}
            st.rerun()
    else:
        st.error("❌ Erro ao verificar email. O token pode ter expirado.")
        if st.button("Voltar ao Login"):
            st.session_state.pop('verify-email', None)
            st.query_params = {}
            st.rerun()











if __name__ == "__main__":
    main()
