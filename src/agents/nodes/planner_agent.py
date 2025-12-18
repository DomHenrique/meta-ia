"""
Planner Agent - Creates complete, structured, and actionable campaign plans with approval flow.
"""

import json
import re
import uuid
from typing import Dict, Any, List, Optional

from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.json import JsonOutputParser
from src.agents.states.state import AgentState
from src.agents.states.state_helpers import ValidationHelper
from src.config.settings import Settings
from src.agents.tools.audience_tools import audience_data_tool


class PlannerAgent:
    """
    Agente especializado em criar planos de campanha estruturados com fluxo de aprovação.
    - Usa o briefing coletado pelo CustomerServiceAgent
    - Gera plano estruturado em JSON
    - Aguarda aprovação do usuário antes de passar para execução
    - Permite refinamentos baseado em feedback
    """
    
    def __init__(self, db_manager=None):
        self.name = "planner_agent"
        self.settings = Settings()
        self.db_manager = db_manager
        
        # Inicializar modelo LLM
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o",
                temperature=0.4,
                model_kwargs={"response_format": {"type": "json_object"}}
            )

    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Processa o plano de campanha:
        1. Cria plano inicial baseado no briefing
        2. Apresenta para aprovação
        3. Processa feedback e refina se necessário
        """
        
        # Inicializar/incrementar contador
        plan_iterations = state.get("plan_iterations", 0)
        state["plan_iterations"] = plan_iterations + 1
        
        # Verificar se é primeira execução ou refinamento
        awaiting_approval = state.get("awaiting_plan_approval", False)
        
        if awaiting_approval:
            # Processar resposta de aprovação
            return self._process_approval_response(state)
        else:
            # Criar novo plano
            return self._create_new_plan(state)
    
    def _create_new_plan(self, state: AgentState) -> Dict[str, Any]:
        """Cria um novo plano baseado no briefing"""
        
        # Obter briefing data
        briefing_data = state.get("briefing_data", {})
        
        # === NOVA FUNCIONALIDADE: Validar briefing antes de criar plano ===
        briefing_validation = self._validate_briefing(briefing_data)
        state["validation_status"] = briefing_validation
        
        if not briefing_validation["can_proceed"]:
            warnings_text = "\n".join(f"- {w}" for w in briefing_validation.get("warnings", []))
            return {
                "messages": [
                    AIMessage(
                        content=f"⚠️ **Briefing incompleto:**\n\n"
                               f"{warnings_text}\n\n"
                               f"Por favor, forneça mais informações para criar um plano completo."
                    )
                ],
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Aguarda mais informações do usuário
            }
        
        if not briefing_data:
            return {
                "messages": [
                    AIMessage(
                        content="❌ Não encontrei informações do briefing. "
                               "Por favor, forneça os detalhes da campanha primeiro."
                    )
                ],
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Aguarda mais informações do usuário
            }
        
        # Buscar audiências disponíveis
        try:
            available_audiences = audience_data_tool.get_all_audiences()
        except Exception as e:
            return {
                "messages": [
                    AIMessage(
                        content=f"⚠️ Erro ao buscar audiências disponíveis: {e}\n\n"
                               "Vou criar um plano básico sem segmentação específica."
                    )
                ],
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Aguarda mais informações do usuário (ou confirmação para prosseguir)
            }
        
        # Verificar se há feedback para refinamento
        refinement_feedback = state.get("plan_refinement_feedback")
        previous_plan = state.get("campaign_plan_json")
        
        # Criar/refinar plano estruturado
        structured_plan = self._generate_campaign_plan(
            briefing_data,
            available_audiences,
            refinement_feedback,
            previous_plan
        )
        
        if not structured_plan:
            return {
                "messages": [
                    AIMessage(
                        content="❌ Não consegui gerar um plano de campanha. "
                               "Poderia fornecer mais detalhes?"
                    )
                ],
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Aguarda mais informações do usuário
            }
        
        # Adicionar ID único ao plano
        plan_id = str(uuid.uuid4())
        structured_plan['plan_id'] = plan_id
        
        # Salvar no banco de dados
        user_id = state.get("session_info", {}).get("user_id")
        if self.db_manager and user_id:
            try:
                self.db_manager.save_campaign_plan(plan_id, user_id, structured_plan)
            except Exception as e:
                print(f"⚠️ Erro ao salvar plano no banco: {e}")
        
        # Formatar apresentação para o usuário
        user_message = self._format_plan_for_approval(structured_plan)
        
        return {
            "messages": [AIMessage(content=user_message)],
            "campaign_plan_json": structured_plan,
            "awaiting_plan_approval": True,
            "plan_approved": False,
            "plan_iterations": state["plan_iterations"],
            "next_agent": "__end__" # Aguarda aprovação/rejeição do usuário
        }
    
    def _process_approval_response(self, state: AgentState) -> Dict[str, Any]:
        """Processa a resposta de aprovação do usuário"""
        
        messages = state.get("messages", [])
        last_message = self._get_last_human_message(messages)
        
        if not last_message:
            return {
                "messages": [
                    AIMessage(
                        content="⏳ Aguardando sua resposta sobre o plano apresentado."
                    )
                ],
                "awaiting_plan_approval": True,
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Continua aguardando resposta do usuário
            }
        
        # Analisar resposta
        user_response = last_message.lower().strip()
        
        # Palavras-chave de aprovação
        approval_keywords = ["aprovar", "aprovado", "ok", "sim", "confirmar", "prosseguir", "executar"]
        rejection_keywords = ["não", "nao", "rejeitar", "mudar", "alterar", "modificar", "refazer"]
        
        is_approved = any(keyword in user_response for keyword in approval_keywords)
        is_rejected = any(keyword in user_response for keyword in rejection_keywords)
        
        if is_approved and not is_rejected:
            # Plano aprovado - vai para executor
            return {
                "messages": [
                    AIMessage(
                        content="✅ **Plano aprovado!**\n\n"
                               "Iniciando a execução da campanha. "
                               "Você receberá atualizações em tempo real..."
                    )
                ],
                "plan_approved": True,
                "awaiting_plan_approval": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "executor" # Passa para o ExecutorAgent
            }
        
        elif is_rejected:
            # Plano rejeitado - solicitar feedback
            # Extrair feedback do usuário
            feedback = self._extract_feedback(last_message)
            
            return {
                "messages": [
                    AIMessage(
                        content="📝 Entendi que deseja ajustes no plano.\n\n"
                               "Vou refinar a estratégia baseado no seu feedback. "
                               "Aguarde um momento..."
                    )
                ],
                "plan_approved": False,
                "awaiting_plan_approval": False,
                "plan_refinement_feedback": feedback,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Aguarda o feedback do usuário para re-entrar no planner
            }
        
        else:
            # Resposta ambígua - solicitar clarificação
            return {
                "messages": [
                    AIMessage(
                        content="🤔 Não entendi sua resposta.\n\n"
                               "Por favor, responda:\n"
                               "• **'Aprovar'** ou **'OK'** para executar o plano\n"
                               "• **'Modificar'** seguido do que deseja alterar para ajustar o plano\n"
                               "• **'Cancelar'** para desistir"
                    )
                ],
                "awaiting_plan_approval": True,
                "plan_approved": False,
                "plan_iterations": state["plan_iterations"],
                "next_agent": "__end__" # Continua aguardando resposta clara do usuário
            }
    
    def _generate_campaign_plan(
        self,
        briefing_data: Dict[str, Any],
        available_audiences: Dict[str, List],
        refinement_feedback: Optional[str] = None,
        previous_plan: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """Gera plano de campanha estruturado usando LLM"""
        
        if not self.llm:
            return self._create_fallback_plan(briefing_data)
        
        # Construir contexto para o LLM
        context_parts = [
            f"**Briefing da Campanha:**\n{json.dumps(briefing_data, indent=2, ensure_ascii=False)}",
            f"\n**Audiências Disponíveis:**\n{json.dumps(available_audiences, indent=2, ensure_ascii=False)}"
        ]
        
        if refinement_feedback and previous_plan:
            context_parts.append(
                f"\n**Plano Anterior:**\n{json.dumps(previous_plan, indent=2, ensure_ascii=False)}"
            )
            context_parts.append(
                f"\n**Feedback do Cliente:**\n{refinement_feedback}"
            )
            instruction = "Refine o plano anterior considerando o feedback do cliente."
        else:
            instruction = "Crie um plano de campanha completo e acionável."
        
        context = "\n".join(context_parts)
        
        prompt = ChatPromptTemplate.from_template(
            """
            Você é um Estrategista de Mídia Paga especialista em Meta Ads.

            {instruction}

            **Contexto:**
            {context}

            **Estrutura JSON de Saída OBRIGATÓRIA:**
            {{
              "campaign_name": "Nome descritivo da campanha",
              "objective": "Objetivo da API Meta [OUTCOME_SALES, OUTCOME_LEADS, OUTCOME_ENGAGEMENT, OUTCOME_AWARENESS, OUTCOME_TRAFFIC]",
              "budget": {{
                "total": "Valor numérico",
                "type": "LIFETIME",
                "currency": "BRL"
              }},
              "duration": {{
                "start_date": "YYYY-MM-DD",
                "end_date": "YYYY-MM-DD"
              }},
              "ad_sets": [
                {{
                  "name": "Nome do Conjunto de Anúncios",
                  "targeting": {{
                    "type": "INTERESTS ou REMARKETING",
                    "audience_ids": ["ID1", "ID2"],
                    "age_range": {{"min": 18, "max": 65}},
                    "genders": ["ALL"],
                    "locations": ["Brasil"]
                  }},
                  "budget_allocation_percentage": 60,
                  "placement": ["facebook", "instagram"]
                }}
              ],
              "creatives_suggestion": "Sugestão de criativos (2-3 linhas)",
              "kpis": {{
                "primary": "CPA, ROAS, CTR, etc",
                "target_value": "Valor esperado"
              }},
              "strategy_notes": "Observações estratégicas importantes"
            }}

            Retorne APENAS o JSON válido, sem texto adicional.
            """
        )
        
        chain = prompt | self.llm | JsonOutputParser()
        
        try:
            plan = chain.invoke({
                "instruction": instruction,
                "context": context
            })
            return plan
        except Exception as e:
            print(f"❌ Erro ao gerar plano com LLM: {e}")
            return self._create_fallback_plan(briefing_data)
    
    def _create_fallback_plan(self, briefing_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria plano básico caso o LLM falhe"""
        return {
            "campaign_name": f"Campanha - {briefing_data.get('objetivo', 'Marketing')}",
            "objective": "OUTCOME_SALES",
            "budget": {
                "total": briefing_data.get('orcamento', '1000'),
                "type": "LIFETIME",
                "currency": "BRL"
            },
            "ad_sets": [
                {
                    "name": "Conjunto Principal",
                    "targeting": {
                        "type": "INTERESTS",
                        "audience_ids": []
                    },
                    "budget_allocation_percentage": 100
                }
            ],
            "creatives_suggestion": "Criativos baseados no objetivo da campanha"
        }
    
    def _format_plan_for_approval(self, plan: Dict[str, Any]) -> str:
        """Formata o plano para apresentação ao usuário"""
        
        budget = plan.get('budget', {})
        duration = plan.get('duration', {})
        kpis = plan.get('kpis', {})
        
        lines = [
            "# 🎯 Plano de Campanha Criado",
            "",
            f"**ID:** `{plan.get('plan_id', 'N/A')}`",
            "",
            "## 📊 Visão Geral",
            f"• **Nome:** {plan.get('campaign_name', 'N/A')}",
            f"• **Objetivo:** {plan.get('objective', 'N/A').replace('OUTCOME_', '').title()}",
            f"• **Orçamento:** R$ {budget.get('total', '0')} ({budget.get('type', 'LIFETIME')})",
            f"• **Período:** {duration.get('start_date', 'A definir')} até {duration.get('end_date', 'A definir')}",
            "",
            "## 🎯 Conjuntos de Anúncios"
        ]
        
        ad_sets = plan.get('ad_sets', [])
        for i, ad_set in enumerate(ad_sets, 1):
            targeting = ad_set.get('targeting', {})
            lines.extend([
                f"\n**{i}. {ad_set.get('name', 'N/A')}**",
                f"   • Orçamento: {ad_set.get('budget_allocation_percentage', 0)}%",
                f"   • Público: {targeting.get('type', 'N/A')}",
                f"   • Audiências: {len(targeting.get('audience_ids', []))} selecionadas",
                f"   • Canais: {', '.join(ad_set.get('placement', ['Facebook', 'Instagram']))}"
            ])
        
        lines.extend([
            "",
            "## 🎨 Criativos",
            plan.get('creatives_suggestion', 'Sugestões não disponíveis'),
            "",
            "## 📈 KPIs",
            f"• **Principal:** {kpis.get('primary', 'N/A')}",
            f"• **Meta:** {kpis.get('target_value', 'A definir')}",
            ""
        ])
        
        if plan.get('strategy_notes'):
            lines.extend([
                "## 💡 Observações Estratégicas",
                plan.get('strategy_notes'),
                ""
            ])
        
        lines.extend([
            "---",
            "",
            "**Você aprova este plano?**",
            "• Digite **'Aprovar'** ou **'OK'** para executar",
            "• Digite **'Modificar'** seguido do que deseja alterar",
            "• Digite **'Cancelar'** para desistir"
        ])
        
        return "\n".join(lines)
    
    def _get_last_human_message(self, messages: List) -> Optional[str]:
        """Extrai a última mensagem do usuário"""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and msg.content:
                return msg.content
        return None
    
    def _validate_briefing(self, briefing_data: Dict[str, Any]) -> Dict[str, Any]:
        """Valida se o briefing tem informações suficientes"""
        checks_passed = []
        warnings = []
        
        # Campos importantes
        important_fields = ["objetivo", "publico_alvo", "orcamento"]
        
        for field in important_fields:
            if field in briefing_data and briefing_data[field]:
                checks_passed.append(f"✅ {field.replace('_', ' ').title()} definido")
            else:
                warnings.append(f"⚠️ {field.replace('_', ' ').title()} não informado")
        
        # Pode prosseguir se tiver pelo menos objetivo
        can_proceed = "objetivo" in briefing_data and briefing_data["objetivo"]
        
        return ValidationHelper.create_validation_status(
            is_valid=len(warnings) == 0,
            checks_passed=checks_passed,
            checks_failed=[],
            warnings=warnings,
            can_proceed=can_proceed
        )
    
    def _extract_feedback(self, message: str) -> str:
        """Extrai feedback útil da mensagem do usuário"""
        # Remove palavras de rejeição para focar no feedback
        feedback = message.lower()
        rejection_words = ["não", "nao", "rejeitar", "modificar", "alterar", "mudar"]
        
        for word in rejection_words:
            feedback = feedback.replace(word, "")
        
        return feedback.strip() or message