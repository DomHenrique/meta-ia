"""
Interface principal para interagir com os agentes LangGraph
"""

import os
import uuid
from typing import Dict, Any, List, Optional
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnableConfig
from src.agents.graphs.agency_graph import create_agent_graph
from src.agents.states.state import AgentState
from src.agents.tools import initialize_all_tools
from src.api.meta_ads_api import MetaAdsAPI
from src.config.settings import Settings
from src.database.db_manager import DatabaseManager


class LangGraphChatInterface:
    """Interface para interagir com o chat de agentes LangGraph"""
    
    def __init__(self, meta_api: MetaAdsAPI, db_manager: DatabaseManager = None):
        # Carregar configurações
        self.settings = Settings()
        self.meta_api = meta_api  # Armazenar referência para API
        
        # Configurar LangSmith se as credenciais estiverem disponíveis
        if self.settings.LANGSMITH_API_KEY:
            os.environ["LANGCHAIN_API_KEY"] = self.settings.LANGSMITH_API_KEY
            os.environ["LANGCHAIN_PROJECT"] = self.settings.LANGSMITH_PROJECT
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
        
        # Configurar OpenAI se a chave estiver disponível
        if self.settings.OPENAI_API_KEY:
            os.environ["OPENAI_API_KEY"] = self.settings.OPENAI_API_KEY
        
        # Inicializar ferramentas
        initialize_all_tools(meta_api)
        
        # Criar grafo de agentes
        self.agent_graph = create_agent_graph(db_manager=db_manager)
        
        # Banco de dados para histórico do chat
        self.db_manager = db_manager
    
    def send_message(self, message: str, session_info: Optional[Dict[str, Any]] = None) -> str:
        """Envia mensagem para os agentes e retorna resposta"""
        try:
            # Gerar ou obter thread_id
            thread_id = session_info.get("conversation_id") if session_info else str(uuid.uuid4())
            if not thread_id:
                thread_id = str(uuid.uuid4())
            
            # --- SECURITY CHECK & ENFORCEMENT ---
            # Garantir que a conta de anúncios correta está sendo usada
            ad_account_id = None
            if session_info and 'ad_account_id' in session_info:
                ad_account_id = session_info.get('ad_account_id')
                
                # Forçar atualização na instância da API
                if ad_account_id:
                    self.meta_api.selected_account_id = ad_account_id
            
            # Obter histórico do chat do banco de dados
            chat_history = []
            if self.db_manager:
                history = self.db_manager.get_chat_history(thread_id)
                for item in history:
                    if item["message_role"] == "user":
                        chat_history.append(HumanMessage(content=item["message_content"]))
                    elif item["message_role"] == "assistant":
                        chat_history.append(AIMessage(content=item["message_content"]))
            
            # Adicionar a nova mensagem do usuário ao histórico
            messages = chat_history + [HumanMessage(content=message)]
            
            # Obter dados de campanhas do session_info se disponível
            campaigns_data = None
            if session_info and 'campaigns_data' in session_info:
                campaigns_data = session_info.get('campaigns_data')
            
            # Criar estado inicial
            initial_state = AgentState(
                messages=messages,
                user_id=session_info.get("user_id") if session_info else None,
                username=session_info.get("username") if session_info else None,
                user_role=session_info.get("role") if session_info else None,
                session_info=session_info or {},
                ad_account_id=ad_account_id,  # Passar ID da conta explicitamente
                campaigns_data=campaigns_data,  # Passar dados de campanhas para os agentes
                selected_campaign=None,
                analysis_results=None,
                conversation_id=thread_id,
                next_agent=None
            )
            
            # Configurar tracing do LangSmith se disponível
            config: RunnableConfig = {}
            if self.settings.LANGSMITH_API_KEY:
                config = {
                    "configurable": {
                        "thread_id": thread_id
                    }
                }
            
            # Executar o grafo de agentes
            final_state = self.agent_graph.invoke(initial_state, config)
            
            # Extrair resposta final
            response_messages = final_state.get("messages", [])
            response_content = ""
            if response_messages:
                last_message = response_messages[-1]
                response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)
            
            # Salvar mensagens no banco de dados
            if self.db_manager:
                user_id = session_info.get("user_id") if session_info else None
                session_id = session_info.get("session_id") if session_info else None
                
                # Salvar mensagem do usuário
                self.db_manager.save_chat_message(
                    thread_id=thread_id,
                    user_id=user_id,
                    session_id=session_id,
                    message_role="user",
                    message_content=message
                )
                
                # Salvar resposta do assistente
                if response_content:
                    self.db_manager.save_chat_message(
                        thread_id=thread_id,
                        user_id=user_id,
                        session_id=session_id,
                        message_role="assistant",
                        message_content=response_content
                    )
            
            return response_content if response_content else "Desculpe, não consegui processar sua solicitação."
            
        except Exception as e:
            error_msg = f"❌ Erro ao processar sua solicitação: {str(e)}"
            # Salvar erro no banco de dados se disponível
            if self.db_manager:
                thread_id = session_info.get("conversation_id") if session_info else str(uuid.uuid4())
                user_id = session_info.get("user_id") if session_info else None
                session_id = session_info.get("session_id") if session_info else None
                
                self.db_manager.save_chat_message(
                    thread_id=thread_id,
                    user_id=user_id,
                    session_id=session_id,
                    message_role="assistant",
                    message_content=error_msg
                )
            return error_msg
    
    def test_connection(self) -> bool:
        """Testa a conexão com o sistema de agentes"""
        try:
            # Testar com uma mensagem simples
            response = self.send_message("teste")
            return isinstance(response, str) and len(response) > 0
        except Exception:
            return False
    
    def clear_chat_history(self, thread_id: str) -> bool:
        """Limpa o histórico do chat para um thread_id específico"""
        if self.db_manager:
            return self.db_manager.delete_chat_history(thread_id)
        return False