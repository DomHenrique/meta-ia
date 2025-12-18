"""
Página de Configurações
"""

import streamlit as st
from typing import Dict

def show_settings(components: Dict):
    """Página de configurações"""
    # Atualizar atividade do usuário
    from .components import update_last_activity
    update_last_activity()
    
    st.title("⚙️ Configurações")
    
    # Verificar se o usuário é administrador
    current_user = components['jwt_auth'].get_current_user()
    is_admin = current_user and components['user_manager'].is_admin(current_user)
    
    if not is_admin:
        st.warning("⚠️ Apenas administradores podem acessar as configurações.")
        return
    
    tab1, tab2, tab3 = st.tabs(["API Meta", "Banco de Dados", "Registrar Usuário"])
    
    with tab1:
        st.subheader("🔑 Configurações da API Meta")
        
        # Mostrar o token atual do .env
        st.text_input(
            "Access Token (do .env)",
            value=components['settings'].META_ACCESS_TOKEN or "Não configurado",
            type="password",
            disabled=True,
            help="Este token é carregado do arquivo .env"
        )
        
        if st.button("Testar Conexão Meta API"):
            # Usar sempre o token do .env para teste
            if components['meta_api'].test_connection():
                st.success("✅ Conexão com Meta API estabelecida!")
            else:
                st.error("❌ Erro na conexão com Meta API")
        
        st.markdown("---")
        st.subheader("广告服务 Conta de Anúncios")
        
        # Buscar contas de anúncios disponíveis
        with st.spinner("Buscando contas de anúncios..."):
            ad_accounts = components['meta_api'].get_ad_accounts()
        
        if ad_accounts and not ('error' in ad_accounts if isinstance(ad_accounts, dict) else any('error' in acc if isinstance(acc, dict) else False for acc in ad_accounts if isinstance(ad_accounts, list))):
            # Criar opções para o seletor
            account_options = {
                f"{account['name']} ({account['id']})": account['id'] 
                for account in ad_accounts if 'name' in account and 'id' in account
            }
            
            # Adicionar opção para usar todas as contas
            account_options["Selecione uma conta"] = ""
            
            # Valor atual
            current_selection = components['settings'].META_SELECTED_ACCOUNT_ID or ""
            
            # Seletor de conta
            selected_display = st.selectbox(
                "Selecione a conta de anúncios:",
                options=list(account_options.keys()),
                index=list(account_options.values()).index(current_selection) if current_selection in account_options.values() else 0
            )
            
            selected_account_id = account_options[selected_display]
            
            # Botão para salvar a seleção
            if st.button("Salvar Conta Selecionada"):
                # Atualizar a configuração (isso seria melhor com um banco de dados real)
                # Por enquanto, vamos apenas atualizar na sessão e mostrar instruções
                components['meta_api'].set_selected_account(selected_account_id if selected_account_id else None)
                
                st.success("✅ Conta selecionada atualizada!")
                st.info("💡 Para persistir essa configuração permanentemente, adicione a seguinte linha ao seu arquivo .env:")
                if selected_account_id:
                    st.code(f"META_SELECTED_ACCOUNT_ID={selected_account_id}")
                else:
                    st.info("💡 Nenhuma conta específica selecionada. O sistema usará todas as contas disponíveis.")
            
            # Exibir saldo da conta selecionada
            if selected_account_id:
                with st.spinner("Buscando saldo da conta..."):
                    account_balance = components['meta_api'].get_account_balance(selected_account_id)
                
                if account_balance and 'error' not in account_balance:
                    st.markdown("---")
                    st.subheader("💰 Saldo da Conta")
                    
                    # Verificar se o usuário quer ocultar o saldo
                    hide_balance = st.checkbox("Ocultar saldo", key="hide_balance")
                    
                    if not hide_balance:
                        balance = account_balance.get('balance', 0)
                        amount_spent = account_balance.get('amount_spent', 0)
                        currency = account_balance.get('currency', 'BRL')
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Saldo Disponível", f"{currency} {float(balance)/100:.2f}")
                        with col2:
                            st.metric("Total Gasto", f"{currency} {float(amount_spent)/100:.2f}")
                        
                        # Status da conta
                        account_status = account_balance.get('account_status', 'N/A')
                        status_map = {
                            1: "Ativa",
                            2: "Desativada",
                            3: "Encerrada",
                            7: "Pendente de revisão",
                            9: "Em revisão",
                            100: "Pendente de fechamento",
                            101: "Conta encerrada por falta de pagamento",
                            102: "Conta encerrada por violação de termos"
                        }
                        st.write(f"**Status:** {status_map.get(account_status, f'Desconhecido ({account_status})')}")
                    else:
                        st.info("Saldo oculto pelo usuário")
        else:
            st.warning("⚠️ Nenhuma conta de anúncios encontrada. Verifique sua conexão com a API Meta.")
    
    with tab2:
        st.subheader("🗄️ Status do Banco de Dados")
        
        if components['db_manager'].test_connection():
            st.success("✅ Conexão com PostgreSQL estabelecida!")
            
            # Estatísticas do banco
            stats = components['db_manager'].get_database_stats()
            if stats:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Campanhas Armazenadas", stats.get('campaigns_count', 0))
                with col2:
                    st.metric("Último Update", stats.get('last_update', 'N/A'))
        else:
            st.error("❌ Erro na conexão com PostgreSQL")
    
    with tab3:
        st.subheader("📝 Registrar Novo Usuário")
        
        # Mostrar domínios permitidos, se houver
        allowed_domains = components['user_manager'].get_allowed_domains()
        if allowed_domains:
            st.info(f"💡 Domínios permitidos para registro: {', '.join(allowed_domains)}")
        
        with st.form("admin_registration_form"):
            st.subheader("Criar Nova Conta")
            
            username = st.text_input("Nome de Usuário", max_chars=50)
            email = st.text_input("Email", max_chars=100)
            password = st.text_input("Senha", type="password", max_chars=100)
            confirm_password = st.text_input("Confirmar Senha", type="password", max_chars=100)
            
            # Selecionar role do usuário
            role = st.selectbox(
                "Nível de acesso",
                ["user", "viewer", "admin"],
                format_func=lambda x: {
                    "admin": "Administrador",
                    "user": "Usuário Normal",
                    "viewer": "Visualizador"
                }[x]
            )
            
            submit = st.form_submit_button("Registrar Usuário")
            
            if submit:
                # Validações
                if not username:
                    st.error("Por favor, informe um nome de usuário")
                elif not email:
                    st.error("Por favor, informe um email")
                elif not components['user_manager'].is_domain_allowed(email):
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
                    if components['user_manager'].create_user(username, email, password, role=role):
                        st.success("✅ Usuário criado com sucesso!")
                        st.info("📧 Um email de verificação foi enviado. O usuário deve verificar sua conta para ativar o acesso.")
                    else:
                        st.error("❌ Erro ao criar usuário. Nome de usuário ou email já podem estar em uso, ou domínio não permitido.")