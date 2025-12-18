"""
Página do Chat Assistant
"""

import streamlit as st
from typing import Dict
from .cache_utils import clear_cache, get_campaign_plan_by_id

def show_chat_assistant(components: Dict):
    """Chat assistant integrado via LangGraph"""
    # Atualizar atividade do usuário
    from .components import update_last_activity
    update_last_activity()
    
    st.title("💬 Chat Assistant")
    
    # Botão para atualizar dados (limpar cache)
    if st.button("🔄 Limpar Cache de Dados"):
        clear_cache()
        st.success("Cache de dados limpo com sucesso!")
    
    st.info("💡 Faça perguntas sobre suas campanhas e obtenha insights automatizados!")
    
    # Verificar se há um plano selecionado para visualizar
    if 'selected_plan_id' in st.session_state:
        selected_plan_id = st.session_state.selected_plan_id
        st.subheader(f"📋 Visualizando Plano: {selected_plan_id}")
        
        # Buscar o plano do banco de dados
        plan_data = get_campaign_plan_by_id(components.get('db_manager'), selected_plan_id)
        
        if plan_data:
            plan_content = plan_data.get('plan_data', {})
            plan_text = plan_content.get('plan', 'Conteúdo não disponível')
            
            st.markdown(plan_text)
            
            # Botão para aprovar o plano
            if st.button("✅ Aprovar este Plano"):
                # Adicionar comando de aprovação ao chat
                approval_command = f"aprovar plano {selected_plan_id}"
                st.session_state.chat_history.append({"role": "user", "content": approval_command})
                st.rerun()
        else:
            st.error("Plano não encontrado.")
        
        # Limpar o plano selecionado da sessão
        if st.button("⬅️ Voltar ao Chat"):
            del st.session_state.selected_plan_id
            st.rerun()
    
    else:
        # Histórico do chat
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        # Exibir histórico
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])
        
        # Input do usuário
        if prompt := st.chat_input("Digite sua pergunta sobre as campanhas..."):
            # Adicionar mensagem do usuário
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.write(prompt)
            
            # Processar resposta via LangGraph
            with st.chat_message("assistant"):
                with st.spinner("Processando..."):
                    # Gerar ou obter conversation_id
                    if 'conversation_id' not in st.session_state:
                        import uuid
                        st.session_state.conversation_id = str(uuid.uuid4())
                    
                    # Garantir que há um session_id
                    if 'session_id' not in st.session_state:
                        import uuid
                        st.session_state.session_id = str(uuid.uuid4())
                    
                    # Preparar informações da sessão
                    session_info = {
                        "user_id": st.session_state.get('user_id'),
                        "username": st.session_state.get('username'),
                        "role": st.session_state.get('user_role', 'user'),
                        "conversation_id": st.session_state.get('conversation_id'),
                        "session_id": st.session_state.get('session_id')
                    }
                    
                    response = components['langgraph_chat'].send_message(prompt, session_info)
                    
                    if response:
                        st.write(response)
                        st.session_state.chat_history.append({"role": "assistant", "content": response})
                    else:
                        error_msg = "Desculpe, não consegui processar sua pergunta no momento."
                        st.write(error_msg)
                        st.session_state.chat_history.append({"role": "assistant", "content": error_msg})