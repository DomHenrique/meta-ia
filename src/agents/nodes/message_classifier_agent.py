"""
Message Classifier Agent - Routes messages to appropriate agents
"""

import re
import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END
from src.agents.states.state import AgentState
from src.config.settings import Settings


class MessageClassifierAgent:
    """Agente de classificação de mensagens - Direciona mensagens para o agente apropriado"""

    def __init__(self):
        self.name = "message_classifier_agent"
        self.settings = Settings()
        self.logger = logging.getLogger(__name__)

        # Inicializar modelo LLM se OpenAI estiver configurada
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",  # Modelo mais economico
                temperature=0.1
            )
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Classifica a mensagem e direciona para o agente apropriado"""
        self.logger.info("Iniciando execução do MessageClassifierAgent")

        # Obter mensagens
        messages = state.get("messages", [])

        # Encontrar a última mensagem do usuário
        last_message = None
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                last_message = msg
                break

        # Se não houver mensagem do usuário, enviar para o customer service
        if not last_message:
            self.logger.warning("Nenhuma mensagem do usuário encontrada, direcionando para customer service")
            return {
                "messages": [],
                "next_agent": "customer_service_agent"
            }

        self.logger.info(f"Classificando mensagem do usuário: {last_message.content[:100]}...")

        # Classificar a mensagem
        target_agent = self._classify_message(last_message.content)
        self.logger.info(f"Mensagem classificada para agente: {target_agent}")

        # Se for uma mensagem genérica, enviar para o customer service
        if target_agent == "general":
            self.logger.info("Mensagem classificada como genérica, direcionando para customer service")
            return {
                "messages": [],
                "next_agent": "customer_service_agent"
            }

        # Caso contrário, enviar para o agente apropriado
        self.logger.info(f"Encaminhando para agente específico: {target_agent}")
        return {
            "messages": [],
            "next_agent": target_agent
        }
    
    def _classify_message(self, user_message: str) -> str:
        """Classifica a mensagem do usuário e retorna o agente apropriado"""
        self.logger.debug(f"Iniciando classificação da mensagem: {user_message[:100]}...")

        # Se o LLM estiver disponível, usá-lo para classificação
        if self.llm:
            try:
                self.logger.debug("Tentando classificação com LLM...")
                prompt = ChatPromptTemplate.from_messages([
                    ("system", "Você é um especialista em classificação de mensagens para uma agência de marketing digital. "
                              "Com base na mensagem do cliente, determine qual agente deve processar a solicitação:\n"
                              "- Para mensagens genéricas como 'bom dia', 'oi', 'tudo bem?', 'olá', etc., responda 'general'\n"
                              "- Para solicitações de criação/planejamento de campanhas, responda 'planner_agent'\n"
                              "- Para solicitações de análise de dados/performance, responda 'insights_agent'\n"
                              "- Para solicitações de execução/alterações nas campanhas, responda 'executor_agent'\n"
                              "- Para solicitações relacionadas a postagens em mídias sociais, responda 'social_media_agent'\n"
                              "Responda apenas com uma das opções acima: 'general', 'planner_agent', 'insights_agent', 'executor_agent' ou 'social_media_agent'. "
                              "Não adicione nenhuma outra informação."),
                    ("user", "Mensagem do cliente: {message}")
                ])

                chain = prompt | self.llm
                response = chain.invoke({"message": user_message})

                # Verificar se a resposta é válida
                if isinstance(response.content, str):
                    target_agent = response.content.strip().lower()
                    if target_agent in ["general", "planner_agent", "insights_agent", "executor_agent", "social_media_agent"]:
                        self.logger.debug(f"Classificação com LLM: {target_agent}")
                        return target_agent
            except Exception as e:
                self.logger.error(f"Erro ao classificar mensagem com LLM: {e}")

        # Fallback para classificação baseada em palavras-chave
        self.logger.debug("Usando classificação baseada em palavras-chave")
        return self._classify_with_keywords(user_message)
    
    def _classify_with_keywords(self, user_message: str) -> str:
        """Classifica a mensagem usando palavras-chave"""
        try:
            self.logger.debug("Iniciando classificação por palavras-chave")
            message_lower = user_message.lower().strip()

            # Mensagens genéricas (saudações, interações simples)
            general_patterns = [
                r"^(oi|ola|olá|bom dia|boa tarde|boa noite|tudo bem|como vai|e ai|eae|opa|salve)",
                r"^(ola|oi),?.*(bom dia|boa tarde|boa noite)",
                r"^(tudo bem|tudo bom|blz|beleza)",
                r"^(obrigado|obrigada|valeu|vlw)",
                r"^(sim|nao|não|ok|certo)",
                r"^(até|ate|tchau|adeus)",
                r"^(qual|quais|como|onde|quando|por que|porque|pq)",
                r"^.$",  # Mensagens de uma letra
                r"^\d+$"  # Apenas números
            ]

            for pattern in general_patterns:
                if re.match(pattern, message_lower):
                    self.logger.debug("Mensagem classificada como genérica por padrão")
                    return "general"
            
            # Palavras-chave para execução (tem precedência)
            execution_keywords = [
                "executar", "rodar", "ativar", "pausar", "parar", "alterar", "mudar",
                "modificar", "atualizar", "editar", "duplicar", "copiar", "clonar",
                "excluir", "deletar", "remover", "apagar", "corrigir", "ajustar",
                "aprovar", "confirmar", "validar", "orçamento", "orcamento", "budget"
            ]

            # Verificar se é uma solicitação de execução
            for keyword in execution_keywords:
                if keyword in message_lower:
                    # Verificar se é especificamente sobre orçamento/orcamento para execução
                    budget_execution_patterns = [
                        r"(alterar|modificar|ajustar|mudar).*(orçamento|orcamento|budget)",
                        r"(orçamento|orcamento|budget).*(alterar|modificar|ajustar|mudar)"
                    ]
                    for pattern in budget_execution_patterns:
                        if re.search(pattern, message_lower):
                            self.logger.debug(f"Mensagem classificada como execução por padrão de orçamento: {keyword}")
                            return "executor_agent"

                    # Outras palavras de execução
                    other_execution_words = ["executar", "rodar", "ativar", "pausar", "parar", "excluir",
                                           "deletar", "remover", "apagar", "aprovar", "confirmar", "validar",
                                           "duplicar", "copiar", "clonar", "atualizar", "editar"]
                    if keyword in other_execution_words:
                        self.logger.debug(f"Mensagem classificada como execução: {keyword}")
                        return "executor_agent"
            
            # Palavras-chave para insights (palavras completas)
            insights_keywords = [
                "analisar", "relatório", "relatorio", "dados", "métricas", "metricas",
                "performance", "desempenho", "resultado", "resultados", "consultar",
                "status", "situação", "situacao", "relatar", "mostrar", "análise", "analise",
                "saldo", "budget", "verba", "investimento", "investido", "gasto"
            ]

            # Verificar se é uma solicitação de insights (usando word boundaries)
            for keyword in insights_keywords:
                # Usar word boundaries para evitar correspondências parciais
                if re.search(r'\b' + re.escape(keyword) + r'\b', message_lower):
                    self.logger.debug(f"Mensagem classificada como insights: {keyword}")
                    return "insights_agent"
            
            # Palavras-chave para planejamento
            planning_keywords = [
                "criar", "planejar", "nova", "novo", "criação", "planejamento",
                "desenvolver", "elaborar", "montar", "estratégia", "campanha",
                "anúncio", "anuncio", "publicidade", "ads", "ad", "promoção", "promocao", "vamos",
                "investimento", "investir"
            ]

            # Verificar se é uma solicitação de planejamento
            for keyword in planning_keywords:
                if keyword in message_lower:
                    self.logger.debug(f"Mensagem classificada como planejamento: {keyword}")
                    return "planner_agent"
                
            # Palavras-chave para mídias sociais
            social_media_keywords = [
                "postar", "publicar", "postagem", "post", "imagem", "foto", "perfil",
                "página", "page", "facebook", "instagram", "rede social", "social media",
                "usuário", "usuaria", "detalhes", "exportar", "curtida", "like", "comentário", "comment"
            ]

            # Verificar se é uma solicitação de mídias sociais
            for keyword in social_media_keywords:
                if keyword in message_lower:
                    self.logger.debug(f"Mensagem classificada como mídia social: {keyword}")
                    return "social_media_agent"

        except Exception as e:
            self.logger.error(f"Erro ao classificar mensagem com palavras-chave: {e}")

        # Padrão é enviar para o customer service para interações genéricas
        self.logger.debug("Mensagem classificada como genérica por padrão")
        return "general"