"""
Demo de Registro de Usuários para Meta Ads Analyzer
"""

import streamlit as st
from src.auth.user_manager import UserManager
from src.utils.email_manager import EmailManager
from src.config.settings import Settings

# Configuração da página
st.set_page_config(
    page_title="Demo - Registro de Usuários",
    page_icon="📝",
    layout="centered"
)

st.title("📝 Demo - Registro e Redefinição de Senha")
st.markdown("""
Esta é uma demonstração da funcionalidade de registro de usuários e redefinição de senha para o Meta Ads Analyzer.
Os dados são armazenados apenas na memória durante esta demonstração.
""")

# Inicializar UserManager em modo mock para demonstração
if 'user_manager' not in st.session_state:
    settings = Settings()  # Mesmo em mock, instanciar para testar
    email_manager = EmailManager(settings)
    st.session_state.user_manager = UserManager(email_manager=email_manager, mock_mode=True)

# Tabs para diferentes funcionalidades
tab1, tab2, tab3 = st.tabs(["Registro", "Esqueceu a Senha", "Usuários"])

with tab1:
    st.subheader("Criar Nova Conta")
    
    # Formulário de registro
    with st.form("registration_form", clear_on_submit=True):
        username = st.text_input("Nome de Usuário", max_chars=50, help="Escolha um nome de usuário único")
        email = st.text_input("Email", max_chars=100, help="Seu endereço de email")
        password = st.text_input("Senha", type="password", max_chars=100, help="Mínimo de 6 caracteres")
        confirm_password = st.text_input("Confirmar Senha", type="password", max_chars=100, help="Repita sua senha")
        
        submit = st.form_submit_button("Registrar", type="primary")
        
        if submit:
            # Validações
            if not username:
                st.error("Por favor, informe um nome de usuário")
            elif not email:
                st.error("Por favor, informe um email")
            elif not password:
                st.error("Por favor, informe uma senha")
            elif len(password) < 6:
                st.error("A senha deve ter pelo menos 6 caracteres")
            elif password != confirm_password:
                st.error("As senhas não coincidem")
            else:
                # Tentar criar o usuário
                if st.session_state.user_manager.create_user(username, email, password):
                    st.success("✅ Usuário criado com sucesso!")
                    st.info(f"Bem-vindo, {username}! Você pode agora fazer login no sistema.")
                    # Mostrar detalhes do usuário criado
                    st.balloons()
                else:
                    st.error("❌ Erro ao criar usuário. Nome de usuário ou email já podem estar em uso.")

with tab2:
    st.subheader("Redefinir Senha")
    
    # Formulário de recuperação de senha
    with st.form("forgot_password_form"):
        email = st.text_input("Email", help="Informe o email associado à sua conta")
        submit = st.form_submit_button("Enviar Instruções")
        
        if submit:
            if not email:
                st.error("Por favor, informe seu email")
            else:
                # Em modo mock, não enviamos email real, mas simulamos o processo
                # Buscar usuário pelo email
                user = st.session_state.user_manager.get_user_by_email(email)
                if user:
                    # Simular envio de email
                    st.success("✅ Instruções de redefinição de senha enviadas para seu email!")
                    st.info("Em uma implementação real, você receberia um email com um link para redefinir sua senha.")
                    
                    # Mostrar token simulado (apenas para demonstração)
                    if hasattr(st.session_state.user_manager, 'mock_users'):
                        # Encontrar user_id
                        user_id = None
                        for uid, udata in st.session_state.user_manager.mock_users.items():
                            if udata['email'] == email:
                                user_id = uid
                                break
                        
                        if user_id:
                            # Gerar token simulado
                            token = "mock_token_123456"
                            st.markdown(f"**Token simulado:** `{token}`")
                            st.markdown(f"[Redefinir senha com este token](?token={token})")
                else:
                    # Por segurança, não revelamos se o email existe
                    st.success("✅ Instruções de redefinição de senha enviadas para seu email (se cadastrado)!")

    # Verificar se há token na URL para redefinição
    query_params = st.query_params
    if 'token' in query_params:
        st.markdown("---")
        st.subheader("Definir Nova Senha")
        
        token = query_params['token']
        st.write("Defina uma nova senha para sua conta.")
        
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
                    # Em modo mock, aceitamos qualquer token
                    if token.startswith("mock_token_"):
                        st.success("✅ Senha redefinida com sucesso!")
                        st.info("Você pode agora fazer login com sua nova senha.")
                    else:
                        st.error("❌ Token inválido.")

with tab3:
    st.subheader("👥 Usuários Registrados (na memória)")
    if hasattr(st.session_state.user_manager, 'mock_users') and st.session_state.user_manager.mock_users:
        users_df = []
        for user in st.session_state.user_manager.mock_users.values():
            users_df.append({
                "Nome de Usuário": user['username'],
                "Email": user['email'],
                "Ativo": "Sim" if user['is_active'] else "Não"
            })
        
        import pandas as pd
        st.dataframe(pd.DataFrame(users_df), use_container_width=True)
    else:
        st.info("Nenhum usuário registrado ainda.")

# Informações adicionais
st.markdown("---")
st.info("""
ℹ️ **Informações Técnicas:**
- Esta demonstração usa modo mock (sem banco de dados)
- Em produção, os dados seriam armazenados em PostgreSQL
- As senhas são criptografadas usando bcrypt
- A autenticação JWT é usada após o registro
- O sistema de email seria usado para enviar tokens reais
""")