"""
Planner Agent - Creates complete, structured, and actionable campaign plans.
"""

import json
import re
import uuid
import logging
from typing import Dict, Any, List, Optional

from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.json import JsonOutputParser
from src.agents.states.state import AgentState
from src.config.settings import Settings
# Importando as ferramentas de forma centralizada e robusta
from src.agents.tools.audience_tools import audience_data_tool

class PlannerAgent:
    """
    Agente especializado em criar planos de campanha estruturados, prontos para execução.
    Ele extrai os requisitos do usuário, consulta as ferramentas de audiência e gera
    um plano de ação em formato JSON, que é então passado para o ExecutorAgent.
    """

    def __init__(self, db_manager=None):
        self.name = "planner_agent"
        self.settings = Settings()
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)

        # Inicializar modelo LLM se OpenAI estiver configurada
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o",  # Usar um modelo mais robusto para garantir a saída JSON
                temperature=0.4,
                model_kwargs={"response_format": {"type": "json_object"}} # Forçar a saída JSON
            )

    def run(self, state: AgentState) -> Dict[str, Any]:
        """Cria um plano de campanha estruturado e o prepara para execução."""
        self.logger.info("Iniciando execução do PlannerAgent")
        messages = state.get("messages", [])

        # 1. Extrair detalhes da solicitação do usuário
        user_request = self._get_last_human_message(messages)
        if not user_request:
            self.logger.warning("Nenhuma mensagem do usuário encontrada")
            return {
                "messages": [AIMessage(content="Não consegui entender sua solicitação. Poderia detalhar o que você precisa para a campanha?")],
                "next_agent": END  # Termina se não houver instrução
            }

        self.logger.info(f"Processando solicitação do usuário: {user_request[:100]}...")
        campaign_details = self._extract_campaign_details(user_request)

        # 2. Utilizar a ferramenta para buscar audiências disponíveis
        try:
            self.logger.info("Buscando audiências disponíveis...")
            available_audiences = audience_data_tool.get_all_audiences()
            self.logger.info(f"Audiências obtidas: {len(available_audiences)} encontradas")
        except Exception as e:
            self.logger.error(f"Erro ao buscar audiências: {e}")
            # Lidar com falhas na ferramenta de audiência
            return {
                "messages": [AIMessage(content=f"Ocorreu um erro ao buscar as audiências disponíveis: {e}. Não consigo prosseguir com o planejamento.")],
                "next_agent": END
            }

        # 3. Criar o plano de campanha estruturado (JSON)
        self.logger.info("Criando plano de campanha estruturado...")
        structured_plan = self._create_structured_campaign_plan(campaign_details, available_audiences)

        if not structured_plan:
            self.logger.error("Falha ao gerar plano de campanha")
            return {
                "messages": [AIMessage(content="Desculpe, não consegui gerar um plano de campanha com os detalhes fornecidos. Poderia tentar reformular seu pedido?")],
                "next_agent": END
            }

        plan_id = str(uuid.uuid4())
        structured_plan['plan_id'] = plan_id
        self.logger.info(f"Plano criado com sucesso, ID: {plan_id}")

        # 4. Formatar um resumo do plano para o usuário
        user_facing_summary = self._format_plan_for_user(structured_plan)

        # 5. Salvar o plano no banco de dados (opcional, mas recomendado)
        user_id = state.get("session_info", {}).get("user_id")
        if self.db_manager and user_id:
            try:
                self.db_manager.save_campaign_plan(plan_id, user_id, structured_plan)
                self.logger.info(f"Plano {plan_id} salvo no banco de dados para o usuário {user_id}")
            except Exception as e:
                self.logger.error(f"Erro ao salvar plano no banco de dados: {e}")

        # 6. Preparar o estado para o próximo agente (Executor)
        self.logger.info(f"Encaminhando plano {plan_id} para executor_agent")
        return {
            "messages": [
                AIMessage(content=user_facing_summary)
            ],
            "campaign_plan_json": structured_plan,  # O plano estruturado para o Executor
            "next_agent": "executor_agent"  # Handoff para o ExecutorAgent
        }

    def _get_last_human_message(self, messages: List) -> Optional[str]:
        """Extrai o conteúdo da última mensagem humana."""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and msg.content:
                return msg.content
        return None

    def _extract_campaign_details(self, user_request: str) -> Dict[str, Any]:
        """Usa o LLM para extrair detalhes da campanha da solicitação do cliente em JSON."""
        if not self.llm:
            self.logger.warning("LLM não disponível, usando fallback para extração de detalhes")
            # Fallback simples se o LLM não estiver disponível
            return {"product_name": user_request, "campaign_objective": "Conversão", "budget": "Não especificado"}

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Você é um assistente que extrai informações de uma solicitação de campanha. "
             "Extraia os seguintes detalhes: nome do produto/serviço, objetivo principal (ex: VENDAS, LEADS, ALCANCE), "
             "orçamento total e qualquer detalhe sobre o público-alvo. "
             "Responda APENAS em formato JSON com as chaves: 'product_name', 'campaign_objective', 'budget', 'target_audience_details'."),
            ("user", "Solicitação: {request}")
        ])

        chain = prompt | self.llm | JsonOutputParser()
        try:
            self.logger.debug(f"Extraindo detalhes da solicitação: {user_request[:100]}...")
            details = chain.invoke({"request": user_request})
            self.logger.debug(f"Detalhes extraídos: {details}")
            return details
        except Exception as e:
            self.logger.error(f"Erro ao extrair detalhes com LLM: {e}")
            return {"error": "Falha ao extrair detalhes", "original_request": user_request}

    def _create_structured_campaign_plan(self, campaign_details: Dict[str, Any], available_audiences: Dict[str, List]) -> Optional[Dict[str, Any]]:
        """Cria um plano de campanha detalhado e estruturado em formato JSON usando o LLM."""
        if not self.llm:
            self.logger.error("LLM não disponível para criação do plano estruturado")
            return None

        prompt = ChatPromptTemplate.from_template(
            """
            Você é um Estrategista de Mídia Paga especialista em Meta Ads. Sua tarefa é criar um plano de campanha completo e acionável em formato JSON.

            **Contexto:**
            - Detalhes da Solicitação: {details}
            - Audiências Disponíveis na Conta: {audiences}

            **Sua Tarefa:**
            Crie um plano de campanha em JSON que o ExecutorAgent possa usar para criar a campanha via API. O JSON deve seguir ESTRITAMENTE a estrutura abaixo.

            **Estrutura JSON de Saída OBRIGATÓRIA:**
            {{
              "campaign_name": "Um nome claro e descritivo para a campanha (ex: Vendas - [Nome do Produto] - [Mês/Ano])",
              "objective": "O objetivo da campanha para a API do Meta. Escolha um desta lista: [OUTCOME_SALES, OUTCOME_LEADS, OUTCOME_ENGAGEMENT, OUTCOME_AWARENESS, OUTCOME_TRAFFIC]",
              "budget": {{
                "total": "O valor numérico do orçamento total, extraído dos detalhes.",
                "type": "LIFETIME"
              }},
              "ad_sets": [
                {{
                  "name": "Nome do Conjunto de Anúncios (ex: Prospecção - Interesses em Tecnologia)",
                  "targeting": {{
                    "type": "INTERESTS",
                    "audience_ids": ["ID_DA_AUDIENCIA_1", "ID_DA_AUDIENCIA_2"]
                  }},
                  "budget_allocation_percentage": "Porcentagem do orçamento total para este conjunto (ex: 60)"
                }},
                {{
                  "name": "Nome do Conjunto de Anúncios (ex: Remarketing - Visitantes do Site 30D)",
                  "targeting": {{
                    "type": "REMARKETING",
                    "audience_ids": ["ID_DE_REMARKETING_1"]
                  }},
                  "budget_allocation_percentage": "Porcentagem do orçamento total para este conjunto (ex: 40)"
                }}
              ],
              "creatives_suggestion": "Uma sugestão de 2-3 linhas sobre o tipo de criativo a ser usado. Ex: 'Usar vídeos curtos mostrando o produto em uso e imagens com depoimentos de clientes.'"
            }}

            Analise a solicitação e as audiências disponíveis e preencha a estrutura JSON com a melhor estratégia.
            SEMPRE retorne um JSON válido e nada mais.
            """
        )

        chain = prompt | self.llm | JsonOutputParser()
        try:
            self.logger.debug("Gerando plano de campanha estruturado com LLM...")
            plan = chain.invoke({
                "details": json.dumps(campaign_details),
                "audiences": json.dumps(available_audiences)
            })
            self.logger.info("Plano de campanha estruturado gerado com sucesso")
            return plan
        except Exception as e:
            self.logger.error(f"Erro ao gerar plano estruturado: {e}")
            return None

    def _format_plan_for_user(self, plan: Dict[str, Any]) -> str:
        """Formata o plano JSON em uma mensagem legível para o usuário em Markdown."""
        self.logger.debug("Formatando plano para usuário")
        lines = [
            f"## 🚀 Plano de Campanha Criado com Sucesso!",
            f"**ID do Plano:** `{plan.get('plan_id', 'N/A')}`",
            f"\n### Visão Geral",
            f"- **Nome da Campanha:** {plan.get('campaign_name', 'N/A')}",
            f"- **Objetivo:** {plan.get('objective', 'N/A').replace('OUTCOME_', '').title()}",
            f"- **Orçamento Total:** R$ {plan.get('budget', {}).get('total', '0.00')}",

            "\n### Estrutura da Campanha"
        ]

        ad_sets = plan.get('ad_sets', [])
        if ad_sets:
            for ad_set in ad_sets:
                lines.append(f"- **Conjunto de Anúncios:** {ad_set.get('name', 'N/A')} ({ad_set.get('budget_allocation_percentage', '0')}%)")
                targeting = ad_set.get('targeting', {})
                lines.append(f"  - **Público:** {targeting.get('type', 'N/A').title()} (IDs: {', '.join(targeting.get('audience_ids', []))})")

        lines.append(f"\n### Sugestão de Criativos")
        lines.append(f"{plan.get('creatives_suggestion', 'Nenhuma sugestão fornecida.')}")

        lines.append("\n**O plano foi enviado para execução. Você será notificado assim que a campanha for criada.**")

        return "\n".join(lines)