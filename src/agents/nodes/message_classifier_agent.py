"""
Message Classifier Agent - Context-aware routing to appropriate agents
"""

import re
from typing import Dict, Any, Optional
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END
from src.agents.states.state import AgentState
from src.config.settings import Settings


class MessageClassifierAgent:
    """
    Agente de classificação de mensagens com consciência de contexto.
    - Detecta em qual etapa do fluxo o usuário está
    - Roteia mensagens considerando o estado da conversa
    - Evita roteamentos desnecessários durante fluxos ativos
    """
    
    def __init__(self):
        self.name = "message_classifier_agent"
        self.settings = Settings()
        
        # Inicializar modelo LLM
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",
                temperature=0.1
            )
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Roteador central do grafo. Analisa o estado e determina o próximo agente a ser executado.
        A lógica de roteamento é priorizada com base no estado atual do fluxo de trabalho.
        """
        
        # 0. Tratamento de solicitações não resolvidas (prioridade máxima)
        if state.get("unhandled_request"):
            state.pop("unhandled_request")
            return {"next_agent": "__end__"}

        # 1. Roteamento pós-Executor
        # Verifica se 'execution_success' existe e não é None.
        if state.get("execution_success") is not None:
            was_successful = state.pop("execution_success")
            
            if was_successful:
                next_agent = "insights" if state.get("request_analysis") else "__end__"
            else:
                next_agent = "planner"
            return {"next_agent": next_agent}

        # 2. Roteamento pós-Planner
        # Se um plano foi rejeitado, volta para o planner para refinamento.
        if state.get("plan_approved") is not None:
            was_approved = state.pop("plan_approved")
            
            if was_approved:
                next_agent = "executor"
            else:
                # Rejeitado, volta ao planner para coletar feedback e refazer.
                next_agent = "planner"
            return {"next_agent": next_agent}

        # 3. Roteamento pós-CustomerService
        if state.get("briefing_complete"):
            state["briefing_complete"] = False
            return {"next_agent": "planner"}
        
        # 4. Roteamento pós-SocialMedia
        if state.get("social_media_results") is not None:
            state.pop("social_media_results")
            next_agent = "insights" if state.get("request_analysis") else "__end__"
            return {"next_agent": next_agent}

        # 5. Classificação da mensagem do usuário (se nenhum fluxo ativo for detectado)
        messages = state.get("messages", [])
        last_message = self._get_last_user_message(messages)
        
        if not last_message:
            return {"next_agent": "customer_service"}
        
        target_agent_name = self._classify_message(last_message.content, state)
        
        node_name = target_agent_name.replace("_agent", "")

        return {"next_agent": node_name}
    
    def _get_last_user_message(self, messages: list) -> Optional[HumanMessage]:
        """Obtém a última mensagem do usuário"""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                return msg
        return None
    
    def _classify_message(self, user_message: str, state: AgentState) -> str:
        """
        Classifica a mensagem considerando o histórico e contexto.
        Retorna o nome do agente apropriado.
        """
        
        # Se o LLM estiver disponível, usar classificação inteligente
        if self.llm:
            try:
                return self._classify_with_llm(user_message, state)
            except Exception as e:
                print(f"⚠️ Erro ao classificar com LLM: {e}")
        
        # Fallback para classificação por palavras-chave
        return self._classify_with_keywords(user_message)
    
    def _classify_with_llm(self, user_message: str, state: AgentState) -> str:
        """Classifica usando LLM com contexto"""
        
        # Construir contexto da conversa
        recent_messages = state.get("messages", [])[-5:]  # Últimas 5 mensagens
        context = "\n".join([
            f"{'Usuario' if isinstance(m, HumanMessage) else 'Assistente'}: {m.content[:100]}"
            for m in recent_messages
        ])
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", 
             """Você é um especialista em classificação de mensagens para uma agência de marketing digital.
             
             Analise a mensagem e o contexto para determinar qual agente deve processá-la:
             
             **Agentes Disponíveis:**
             
             1. **customer_service_agent** - Para:
                - Saudações e mensagens genéricas (oi, olá, bom dia)
                - Dúvidas gerais sobre a agência
                - Início de solicitações sem contexto claro
                
             2. **planner_agent** - Para:
                - Criar nova campanha
                - Planejar estratégia de marketing
                - Desenvolver plano de mídia
                - Palavras: "criar", "planejar", "nova campanha", "estratégia"
                
             3. **executor_agent** - Para:
                - Executar/ativar campanha já planejada
                - Pausar/parar campanhas
                - Alterar orçamento/configurações
                - Palavras: "executar", "ativar", "pausar", "alterar", "modificar"
                
             4. **insights_agent** - Para:
                - Analisar dados/performance
                - Ver relatórios e métricas
                - Consultar status/resultados
                - Palavras: "analisar", "relatório", "performance", "dados", "métricas"
                
             5. **social_media_agent** - Para:
                - Gerenciar postagens em redes sociais
                - Publicar conteúdo
                - Gerenciar páginas/perfis
                - Palavras: "postar", "publicar", "facebook", "instagram", "rede social"
             
             **Contexto da conversa:**
             {context}
             
             Responda APENAS com o nome do agente: customer_service_agent, planner_agent, executor_agent, insights_agent, ou social_media_agent.
             Não adicione explicações."""),
            ("user", "Mensagem atual: {message}")
        ])
        
        chain = prompt | self.llm
        response = chain.invoke({
            "message": user_message,
            "context": context or "Sem contexto anterior"
        })
        
        # Validar resposta
        agent_name = response.content.strip().lower()
        valid_agents = [
            "customer_service_agent",
            "planner_agent", 
            "executor_agent",
            "insights_agent",
            "social_media_agent"
        ]
        
        if agent_name in valid_agents:
            return agent_name
        
        # Se resposta inválida, usar fallback
        return self._classify_with_keywords(user_message)
    
    def _classify_with_keywords(self, user_message: str) -> str:
        """Classifica usando palavras-chave (fallback)"""
        try:
            message_lower = user_message.lower().strip()
            
            # 1. MENSAGENS GENÉRICAS (prioridade alta)
            if self._is_generic_message(message_lower):
                return "customer_service_agent"
            
            # 2. APROVAÇÃO/CONFIRMAÇÃO (contexto de planos)
            approval_patterns = [
                r"\b(aprovar|aprovado|aprovar|ok|sim|confirmar|prosseguir|executar|vai|vamos)\b",
                r"^(ok|sim|yes|confirmo)$"
            ]
            for pattern in approval_patterns:
                if re.search(pattern, message_lower):
                    # Se é apenas confirmação curta, vai para planner (que está aguardando)
                    if len(message_lower.split()) <= 3:
                        return "planner_agent"
            
            # 3. MODIFICAÇÃO/REJEIÇÃO (contexto de planos)
            rejection_patterns = [
                r"\b(não|nao|rejeitar|modificar|alterar|mudar|ajustar|refazer)\b.*\b(plano|campanha|estratégia|estrategia)\b"
            ]
            for pattern in rejection_patterns:
                if re.search(pattern, message_lower):
                    return "planner_agent"
            
            # 4. EXECUÇÃO (tem precedência sobre insights)
            execution_keywords = [
                "executar", "rodar", "ativar", "iniciar", "começar",
                "pausar", "parar", "desativar", "encerrar",
                "excluir", "deletar", "remover", "apagar",
                "duplicar", "copiar", "clonar"
            ]
            if any(keyword in message_lower for keyword in execution_keywords):
                return "executor_agent"
            
            # 5. INSIGHTS/ANÁLISE
            insights_keywords = [
                "analisar", "análise", "analise",
                "relatório", "relatorio", "report",
                "performance", "desempenho",
                "resultado", "resultados",
                "métrica", "metrica", "métricas", "metricas",
                "dados", "data",
                "status", "situação", "situacao",
                "consultar", "verificar", "checar",
                "mostrar", "exibir", "visualizar",
                "saldo", "gasto", "investido", "investimento"
            ]
            for keyword in insights_keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', message_lower):
                    return "insights_agent"
            
            # 6. PLANEJAMENTO
            planning_keywords = [
                "criar", "novo", "nova",
                "planejar", "planejamento", "plano",
                "desenvolver", "elaborar", "montar",
                "estratégia", "estrategia",
                "campanha", "anúncio", "anuncio",
                "publicidade", "ads", "ad",
                "promoção", "promocao",
                "lançar", "lancar", "lançamento"
            ]
            if any(keyword in message_lower for keyword in planning_keywords):
                return "customer_service_agent"  # Vai para CS que inicia o briefing
            
            # 7. MÍDIAS SOCIAIS
            social_media_keywords = [
                "postar", "publicar", "postagem", "post",
                "facebook", "instagram", "twitter", "linkedin",
                "rede social", "redes sociais", "social media",
                "página", "pagina", "page", "perfil", "profile",
                "foto", "imagem", "vídeo", "video"
            ]
            if any(keyword in message_lower for keyword in social_media_keywords):
                return "social_media_agent"
            
        except Exception as e:
            print(f"⚠️ Erro ao classificar com keywords: {e}")
        
        # Padrão: enviar para customer service
        return "customer_service_agent"
    
    def _is_generic_message(self, message: str) -> bool:
        """Verifica se é mensagem genérica"""
        generic_patterns = [
            r"^(oi|ola|olá|hey|ei)$",
            r"^(bom dia|boa tarde|boa noite)$",
            r"^(tudo bem|tudo bom|blz|beleza)(\?)?$",
            r"^(obrigado|obrigada|valeu|vlw|thanks)$",
            r"^(tchau|até|ate|adeus|bye)$",
            r"^(sim|não|nao|ok|certo)$",
            r"^.$",  # Uma letra
            r"^\d+$"  # Apenas números
        ]
        
        for pattern in generic_patterns:
            if re.match(pattern, message):
                return True
        
        return False
    
    def _get_conversation_summary(self, messages: list) -> str:
        """Gera resumo das últimas mensagens para contexto"""
        if not messages:
            return "Sem histórico"
        
        recent = messages[-3:]  # Últimas 3 mensagens
        summary = []
        
        for msg in recent:
            if isinstance(msg, HumanMessage):
                summary.append(f"Usuário: {msg.content[:80]}...")
            elif isinstance(msg, AIMessage):
                summary.append(f"Bot: {msg.content[:80]}...")
        
        return "\n".join(summary)