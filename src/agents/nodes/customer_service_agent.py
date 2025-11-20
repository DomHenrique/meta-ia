"""
Customer Service Agent - Main interface for client interactions
"""

import json
import re
from typing import Dict, Any, Optional
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END
from src.agents.states.state import AgentState
from src.config.settings import Settings


class CustomerServiceAgent:
    """Agente de atendimento ao cliente da agencia de marketing"""
    
    def __init__(self):
        self.name = "customer_service_agent"
        self.settings = Settings()
        
        # Inicializar modelo LLM se OpenAI estiver configurada
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",  # Modelo mais economico
                temperature=0.3
            )
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Processa a interacao com o cliente"""
        # Obter mensagens
        messages = state.get("messages", [])
        
        # Processar mensagem normal do cliente
        last_message = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                last_message = msg
                break
        
        # Se nao houver mensagem do cliente, enviar mensagem de boas-vindas
        if not last_message:
            return {
                "messages": [
                    AIMessage(
                        content="Ola! Sou o assistente da sua agencia de marketing. Como posso ajudá-lo hoje?"
                    )
                ]
            }
        
        # Gerar resposta apropriada para mensagens genéricas
        response = self._generate_response(last_message.content)
        
        return {
            "messages": [
                AIMessage(content=response)
            ]
        }
    
    def _generate_response(self, user_message: str) -> str:
        """Gera uma resposta apropriada para o cliente"""
        # Se a mensagem for genérica (saudações, etc.), responder de forma amigável
        if self._is_generic_message(user_message):
            return self._generate_generic_response(user_message)
        
        # Para outras mensagens genéricas, responder de forma geral
        return "Ola! Sou o assistente da sua agencia de marketing. " \
               "Posso ajudar você com analises de campanhas, planejamento de estrategias ou execucao de acoes. " \
               "Me diga o que voce precisa!"
    
    def _is_generic_message(self, message: str) -> bool:
        """Verifica se a mensagem é genérica (saudações, interações simples)"""
        try:
            message_lower = message.lower().strip()
            
            # Padrões para mensagens genéricas
            generic_patterns = [
                r"^(oi|ola|olá|bom dia|boa tarde|boa noite|tudo bem|como vai|e ai|eae|opa|salve)",
                r"^(ola|oi),?.*(bom dia|boa tarde|boa noite)",
                r"^(tudo bem|tudo bom|blz|beleza)",
                r"^(obrigado|obrigada|valeu|vlw)",
                r"^(sim|nao|não|ok|certo)",
                r"^(até|ate|tchau|adeus)",
                r"^.$",  # Mensagens de uma letra
                r"^\d+$"  # Apenas números
            ]
            
            for pattern in generic_patterns:
                if re.match(pattern, message_lower):
                    return True
                    
            return False
        except:
            return True  # Em caso de erro, tratar como mensagem genérica
    
    def _generate_generic_response(self, user_message: str) -> str:
        """Gera uma resposta amigável para mensagens genéricas"""
        try:
            message_lower = user_message.lower().strip()
            
            # Saudações
            if re.match(r"^(oi|ola|olá)", message_lower):
                return "Olá! Como posso ajudar você hoje?"
            elif re.match(r"^(bom dia)", message_lower):
                return "Bom dia! Como posso ajudar você hoje?"
            elif re.match(r"^(boa tarde)", message_lower):
                return "Boa tarde! Como posso ajudar você hoje?"
            elif re.match(r"^(boa noite)", message_lower):
                return "Boa noite! Como posso ajudar você hoje?"
            elif re.match(r"^(tudo bem|tudo bom|blz|beleza)", message_lower):
                return "Estou bem, obrigado! Como posso ajudar você hoje?"
            elif re.match(r"^(obrigado|obrigada|valeu|vlw)", message_lower):
                return "De nada! Se precisar de mais alguma coisa, estou à disposição."
            elif re.match(r"^(até|ate|tchau|adeus)", message_lower):
                return "Até mais! Se precisar de ajuda, estou sempre aqui."
                
        except:
            pass
            
        # Resposta padrão para mensagens genéricas
        return "Olá! Sou o assistente da sua agência de marketing. Como posso ajudar você hoje?"