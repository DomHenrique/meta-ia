"""
Customer Service Agent - Coleta de briefing e interface com cliente
"""

import json
import re
from typing import Dict, Any, Optional, List
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from src.agents.states.state import AgentState
from src.config.settings import Settings


class CustomerServiceAgent:
    """Agente de atendimento e coleta de briefing para campanhas de marketing"""
    
    # Campos essenciais do briefing
    BRIEFING_FIELDS = {
        "objetivo": "Qual é o objetivo principal da campanha?",
        "publico_alvo": "Quem é o público-alvo?",
        "orcamento": "Qual é o orçamento disponível?",
        "prazo": "Qual é o prazo para execução?",
        "canais": "Quais canais deseja utilizar (redes sociais, email, ads, etc)?",
    }
    
    # Campos opcionais
    OPTIONAL_FIELDS = {
        "produtos_servicos": "Quais produtos/serviços serão promovidos?",
        "diferenciais": "Quais são os principais diferenciais?",
        "concorrentes": "Quem são os principais concorrentes?",
        "tom_comunicacao": "Qual tom de comunicação deseja (formal, descontraído, técnico)?",
    }
    
    def __init__(self):
        self.name = "customer_service_agent"
        self.settings = Settings()
        
        # Inicializar modelo LLM
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",
                temperature=0.3
            )
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Processa a interação com o cliente e coleta briefing"""
        
        # Inicializar contadores se necessário
        if "briefing_iterations" not in state:
            state["briefing_iterations"] = 0
        
        # Incrementar contador
        state["briefing_iterations"] = state.get("briefing_iterations", 0) + 1
        
        # Obter mensagens
        messages = state.get("messages", [])
        
        # Verificar se já existe um briefing em andamento
        briefing_data = state.get("briefing_data", {})
        briefing_mode = state.get("briefing_mode", False)
        
        # Processar última mensagem do usuário
        last_message = self._get_last_user_message(messages)
        
        # Se não houver mensagem, enviar boas-vindas
        if not last_message:
            return self._welcome_response(state)
        
        user_text = last_message.content
        
        # Verificar se é mensagem genérica
        if self._is_generic_message(user_text) and not briefing_mode:
            return self._handle_generic_message(user_text, state)
        
        # Se não está em modo briefing, verificar intenção
        if not briefing_mode:
            return self._handle_initial_request(user_text, state)
        
        # Se está em modo briefing, coletar informações
        return self._collect_briefing_info(user_text, state, briefing_data)
    
    def _get_last_user_message(self, messages: List) -> Optional[HumanMessage]:
        """Obtém a última mensagem do usuário"""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                return msg
        return None
    
    def _welcome_response(self, state: AgentState) -> Dict[str, Any]:
        """Resposta de boas-vindas"""
        return {
            "messages": [
                AIMessage(
                    content="Olá! 👋 Sou o assistente da sua agência de marketing.\n\n"
                           "Posso ajudar você com:\n"
                           "• Planejamento de campanhas de marketing\n"
                           "• Análises de desempenho\n"
                           "• Gestão de redes sociais\n"
                           "• Insights e relatórios\n\n"
                           "Como posso ajudar você hoje?"
                )
            ],
            "briefing_iterations": 0,
            "next_agent": "__end__" # Após a saudação, aguarda a próxima entrada do usuário
        }
    
    def _is_generic_message(self, message: str) -> bool:
        """Verifica se a mensagem é genérica"""
        try:
            message_lower = message.lower().strip()
            
            generic_patterns = [
                r"^(oi|ola|olá|bom dia|boa tarde|boa noite|e ai|eae|opa)$",
                r"^(tudo bem|tudo bom|blz|beleza)$",
                r"^(obrigado|obrigada|valeu|vlw)$",
                r"^(sim|nao|não|ok|certo)$",
                r"^(até|ate|tchau|adeus)$",
            ]
            
            for pattern in generic_patterns:
                if re.match(pattern, message_lower):
                    return True
                    
            return False
        except:
            return False
    
    def _handle_generic_message(self, user_text: str, state: AgentState) -> Dict[str, Any]:
        """Trata mensagens genéricas"""
        message_lower = user_text.lower().strip()
        
        responses = {
            "greeting": "Olá! Como posso ajudar você hoje?",
            "morning": "Bom dia! Como posso ajudar você hoje?",
            "afternoon": "Boa tarde! Como posso ajudar você hoje?",
            "evening": "Boa noite! Como posso ajudar você hoje?",
            "thanks": "De nada! Se precisar de mais alguma coisa, estou à disposição.",
            "goodbye": "Até mais! Estou sempre aqui se precisar de ajuda.",
        }
        
        response = "Olá! Como posso ajudar você hoje?"
        
        if re.match(r"^(oi|ola|olá)", message_lower):
            response = responses["greeting"]
        elif "bom dia" in message_lower:
            response = responses["morning"]
        elif "boa tarde" in message_lower:
            response = responses["afternoon"]
        elif "boa noite" in message_lower:
            response = responses["evening"]
        elif re.match(r"^(obrigado|obrigada|valeu)", message_lower):
            response = responses["thanks"]
        elif re.match(r"^(até|ate|tchau|adeus)", message_lower):
            response = responses["goodbye"]
        
        return {
            "messages": [AIMessage(content=response)],
            "briefing_iterations": state.get("briefing_iterations", 0),
            "next_agent": "__end__" # Após a mensagem genérica, aguarda a próxima entrada do usuário
        }
    
    def _handle_initial_request(self, user_text: str, state: AgentState) -> Dict[str, Any]:
        """Identifica intenção e inicia coleta de briefing se necessário"""
        
        # Palavras-chave que indicam solicitação de campanha
        campaign_keywords = [
            "campanha", "anuncio", "anúncio", "divulgação", "marketing",
            "promover", "lançar", "estratégia", "plano", "ação"
        ]
        
        user_lower = user_text.lower()
        is_campaign_request = any(keyword in user_lower for keyword in campaign_keywords)
        
        if is_campaign_request:
            # Iniciar coleta de briefing
            return {
                "messages": [
                    AIMessage(
                        content="Ótimo! Vou ajudar você a planejar sua campanha. 🎯\n\n"
                               "Para criar o melhor plano possível, preciso entender alguns detalhes:\n\n"
                               f"**1. {self.BRIEFING_FIELDS['objetivo']}**"
                    )
                ],
                "briefing_mode": True,
                "briefing_data": {"request": user_text},
                "current_field": "objetivo",
                "briefing_iterations": state.get("briefing_iterations", 0)
                # Não define next_agent aqui, pois o fluxo continua dentro do CS
            }
        else:
            # Mensagem não relacionada a campanha - informa ao usuário e sinaliza para encerrar o turno.
            return {
                "messages": [
                    AIMessage(
                        content="Desculpe, não tenho capacidade para ajudar com isso. Minhas especialidades são:\n\n"
                                "• Planejamento de campanhas de marketing\n"
                                "• Análises de desempenho\n"
                                "• Gestão de redes sociais\n\n"
                                "Como posso ajudar com um desses tópicos?"
                    )
                ],
                "unhandled_request": True, # Sinaliza para o classificador que a solicitação não foi tratada.
                "briefing_iterations": state.get("briefing_iterations", 0),
                "next_agent": "__end__" # Irá para __end__ após o message_classifier processar unhandled_request
            }
    
    def _collect_briefing_info(
        self, 
        user_text: str, 
        state: AgentState, 
        briefing_data: Dict
    ) -> Dict[str, Any]:
        """Coleta informações do briefing passo a passo"""
        
        current_field = state.get("current_field")
        
        # Armazenar resposta do campo atual
        if current_field:
            briefing_data[current_field] = user_text
        
        # Determinar próximo campo
        fields_order = list(self.BRIEFING_FIELDS.keys())
        
        try:
            current_index = fields_order.index(current_field)
            next_index = current_index + 1
        except (ValueError, TypeError):
            next_index = 0
        
        # Verificar se coletou todos os campos essenciais
        if next_index >= len(fields_order):
            return self._finalize_briefing(briefing_data, state)
        
        # Perguntar próximo campo
        next_field = fields_order[next_index]
        next_question = self.BRIEFING_FIELDS[next_field]
        
        return {
            "messages": [
                AIMessage(content=f"**{next_index + 1}. {next_question}**")
            ],
            "briefing_data": briefing_data,
            "current_field": next_field,
            "briefing_mode": True,
            "briefing_iterations": state.get("briefing_iterations", 0)
            # Não define next_agent aqui, pois o fluxo continua dentro do CS
        }
    
    def _finalize_briefing(self, briefing_data: Dict, state: AgentState) -> Dict[str, Any]:
        """Finaliza a coleta de briefing e prepara para o planner"""
        
        # Formatar resumo do briefing
        summary = self._format_briefing_summary(briefing_data)
        
        return {
            "messages": [
                AIMessage(
                    content=f"Perfeito! Recebi todas as informações. ✅\n\n"
                           f"**Resumo do Briefing:**\n{summary}\n\n"
                           f"Agora vou criar um plano estratégico completo para sua campanha. "
                           f"Aguarde um momento..."
                )
            ],
            "briefing_data": briefing_data,
            "briefing_mode": False,
            "briefing_complete": True,
            "current_field": None,
            "briefing_iterations": state.get("briefing_iterations", 0),
            "next_agent": "planner" # Envia para o planner após finalizar o briefing
        }
    
    def _format_briefing_summary(self, briefing_data: Dict) -> str:
        """Formata resumo do briefing"""
        summary_lines = []
        
        for field, question in self.BRIEFING_FIELDS.items():
            value = briefing_data.get(field, "Não informado")
            # Extrair apenas a pergunta principal
            field_name = question.split("?")[0].replace("Qual é o ", "").replace("Quem é o ", "").replace("Quais ", "")
            summary_lines.append(f"• **{field_name.capitalize()}:** {value}")
        
        return "\n".join(summary_lines)


def increment_counter(state: AgentState, counter_name: str) -> AgentState:
    """Incrementa contador no estado"""
    current_value = state.get(counter_name, 0)
    state[counter_name] = current_value + 1
    return state