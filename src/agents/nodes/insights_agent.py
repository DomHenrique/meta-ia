"""
Insights Agent - Generates actionable insights from campaign performance data
with intelligent query understanding and context awareness.
"""

from typing import Dict, Any, List, Optional
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from src.agents.states.state import AgentState
from src.agents.states.state_helpers import CacheHelper
from src.config.settings import Settings

# Importar ferramentas de forma segura
try:
    from src.agents.tools.campaign_tools import campaign_tool
    from src.agents.tools.ad_tools import ad_tool, ad_set_tool
    TOOLS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Erro ao importar ferramentas: {e}")
    TOOLS_AVAILABLE = False
    campaign_tool = None
    ad_tool = None
    ad_set_tool = None


class InsightsAgent:
    """
    Agente especializado em análise de campanhas com:
    - Compreensão inteligente de queries
    - Análise contextual de métricas
    - Insights acionáveis e personalizados
    - Detecção de anomalias
    - Recomendações estratégicas
    """

    def __init__(self):
        self.name = "insights_agent"
        self.settings = Settings()

        # Inicializar modelo LLM
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            try:
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0.3,
                    max_tokens=1000  # Aumentado para análises mais completas
                )
            except Exception as e:
                print(f"⚠️ Erro ao inicializar ChatOpenAI: {e}")

        # Testar conexão com API
        self.api_connection_status, self.connection_error_message = self._test_api_connection()

    def _test_api_connection(self) -> tuple[bool, Optional[str]]:
        """Testa conexão com a API do Meta Ads"""
        if not TOOLS_AVAILABLE or not campaign_tool or not hasattr(campaign_tool, 'meta_api'):
            return False, "Ferramentas de campanha não inicializadas."
        
        try:
            meta_api = campaign_tool.meta_api
            if meta_api.test_connection():
                return True, None
            else:
                error_details = getattr(meta_api, 'last_error_message', 'Conexão falhou.')
                return False, f"Falha ao conectar à API: {error_details}"
        except Exception as e:
            return False, f"Exceção ao testar conexão: {e}"

    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Executa análise de campanhas com compreensão inteligente da query.
        """
        
        # Obter query do usuário
        user_query = self._get_user_query(state)
        
        # Analisar intenção da query
        query_intent = self._analyze_query_intent(user_query)
        
        # === NOVA FUNCIONALIDADE: Verificar cache ===
        cache_key = f"insights_{query_intent.get('type')}_{hash(user_query)}"
        cached_data = state.get("cached_results")
        
        if cached_data and cached_data.get("cache_key") == cache_key:
            if CacheHelper.is_cache_valid(cached_data):
                # Retornar dados em cache
                return {
                    "messages": [AIMessage(content=cached_data["data"]["insights_message"])],
                    "campaigns_data": cached_data["data"]["campaigns_data"],
                    "analysis_results": cached_data["data"]["analysis_results"],
                    "query_intent": query_intent,
                    "cached_results": cached_data
                }
        
        # 1. Verificar conexão com API
        if not self.api_connection_status:
            return self._handle_connection_error()
        
        # 2. Buscar dados baseado na intenção
        try:
            campaigns_data = self._fetch_campaign_data(query_intent)
        except Exception as e:
            return self._handle_fetch_error(e)
        
        # 3. Verificar se há dados
        if not campaigns_data:
            return self._handle_no_data(user_query)
        
        # 4. Analisar dados
        analysis_results = self._analyze_campaigns(campaigns_data, query_intent)
        
        # 5. Gerar insights baseados na intenção
        insights_message = self._generate_insights(
            campaigns_data, 
            analysis_results, 
            query_intent,
            user_query
        )
        
        # === NOVA FUNCIONALIDADE: Armazenar em cache ===
        cache_data = CacheHelper.create_cache(
            cache_key=cache_key,
            data={
                "insights_message": insights_message,
                "campaigns_data": campaigns_data,
                "analysis_results": analysis_results
            },
            ttl=300  # 5 minutos
        )
        
        return {
            "messages": [AIMessage(content=insights_message)],
            "campaigns_data": campaigns_data,
            "analysis_results": analysis_results,
            "query_intent": query_intent,
            "cached_results": cache_data
        }

    def _get_user_query(self, state: AgentState) -> str:
        """Extrai a última query do usuário"""
        messages = state.get("messages", [])
        
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and hasattr(msg, 'content'):
                return msg.content
        
        return ""

    def _analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """
        Analisa a intenção da query para personalizar a análise.
        
        Tipos de análise:
        - overview: Visão geral de todas as campanhas
        - specific_campaign: Análise de campanha específica
        - budget: Foco em orçamento e gastos
        - performance: Foco em métricas de performance
        - comparison: Comparação entre campanhas
        - anomaly: Detecção de anomalias
        """
        
        query_lower = query.lower()
        
        intent = {
            "type": "overview",  # padrão
            "focus": [],
            "specific_campaign": None,
            "time_period": None,
            "filters": {}
        }
        
        # Detectar tipo de análise
        if any(word in query_lower for word in ["comparar", "comparação", "versus", "vs", "diferença"]):
            intent["type"] = "comparison"
        
        elif any(word in query_lower for word in ["orçamento", "budget", "gasto", "investido", "verba", "saldo"]):
            intent["type"] = "budget"
            intent["focus"].append("budget")
        
        elif any(word in query_lower for word in ["performance", "desempenho", "resultado", "métricas", "ctr", "cpc", "roas"]):
            intent["type"] = "performance"
            intent["focus"].append("metrics")
        
        elif any(word in query_lower for word in ["problema", "erro", "anomalia", "queda", "baixo"]):
            intent["type"] = "anomaly"
            intent["focus"].append("issues")
        
        # Detectar foco em métricas específicas
        metric_keywords = {
            "ctr": ["ctr", "taxa de clique", "click-through"],
            "cpc": ["cpc", "custo por clique"],
            "impressions": ["impressões", "impressoes", "alcance"],
            "clicks": ["cliques", "clicks"],
            "conversions": ["conversões", "conversoes", "vendas"],
            "roas": ["roas", "retorno"],
            "frequency": ["frequência", "frequencia"]
        }
        
        for metric, keywords in metric_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                intent["focus"].append(metric)
        
        # Detectar período de tempo
        if "hoje" in query_lower:
            intent["time_period"] = "today"
        elif any(word in query_lower for word in ["semana", "últimos 7 dias"]):
            intent["time_period"] = "last_7_days"
        elif any(word in query_lower for word in ["mês", "últimos 30 dias"]):
            intent["time_period"] = "last_30_days"
        
        # Detectar campanha específica (se mencionada)
        # Isso poderia ser mais sofisticado com NER
        if "campanha" in query_lower:
            # Tentar extrair nome da campanha
            # Por simplicidade, deixar como None por enquanto
            pass
        
        return intent

    def _fetch_campaign_data(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Busca dados de campanhas baseado na intenção"""
        
        if not TOOLS_AVAILABLE or not campaign_tool:
            raise Exception("Ferramentas de campanha não disponíveis")
        
        # Buscar dados com filtros baseados na intenção
        campaigns_data = campaign_tool.get_campaigns_summary()
        
        # Aplicar filtros se necessário
        if intent.get("specific_campaign"):
            campaigns_data = [
                c for c in campaigns_data 
                if intent["specific_campaign"].lower() in c.get("campaign_name", "").lower()
            ]
        
        # Se análise de anomalias, buscar dados históricos também
        if intent["type"] == "anomaly" and hasattr(campaign_tool, 'get_historical_data'):
            # Enriquecer dados com histórico
            for campaign in campaigns_data:
                try:
                    campaign["historical"] = campaign_tool.get_historical_data(
                        campaign.get("campaign_id")
                    )
                except:
                    pass
        
        return campaigns_data

    def _analyze_campaigns(
        self, 
        campaigns: List[Dict[str, Any]], 
        intent: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Análise avançada baseada na intenção"""
        
        if not campaigns:
            return {}
        
        # Análise básica (sempre executar)
        basic_analysis = self._basic_analysis(campaigns)
        
        # Análise específica baseada no tipo
        if intent["type"] == "budget":
            specific_analysis = self._budget_analysis(campaigns)
        elif intent["type"] == "performance":
            specific_analysis = self._performance_analysis(campaigns)
        elif intent["type"] == "comparison":
            specific_analysis = self._comparison_analysis(campaigns)
        elif intent["type"] == "anomaly":
            specific_analysis = self._anomaly_detection(campaigns)
        else:
            specific_analysis = {}
        
        # Combinar análises
        return {
            **basic_analysis,
            **specific_analysis,
            "intent_type": intent["type"]
        }

    def _basic_analysis(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Análise básica de métricas"""
        
        total_spend = sum(float(c.get('spend', 0)) for c in campaigns)
        total_clicks = sum(int(c.get('clicks', 0)) for c in campaigns)
        total_impressions = sum(int(c.get('impressions', 0)) for c in campaigns)
        
        avg_cpc = total_spend / total_clicks if total_clicks > 0 else 0.0
        avg_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0.0
        
        # Ordenar por CTR
        sorted_by_ctr = sorted(
            campaigns, 
            key=lambda x: float(x.get('ctr', 0.0)), 
            reverse=True
        )
        
        active_count = sum(1 for c in campaigns if c.get('status', '').upper() == 'ACTIVE')
        
        return {
            "total_spend": total_spend,
            "total_clicks": total_clicks,
            "total_impressions": total_impressions,
            "avg_cpc": avg_cpc,
            "avg_ctr": avg_ctr,
            "best_campaign_ctr": sorted_by_ctr[0] if sorted_by_ctr else None,
            "worst_campaign_ctr": sorted_by_ctr[-1] if sorted_by_ctr else None,
            "active_campaigns": active_count,
            "total_campaigns": len(campaigns)
        }

    def _budget_analysis(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Análise focada em orçamento"""
        
        total_budget = 0
        total_spent = sum(float(c.get('spend', 0)) for c in campaigns)
        daily_budgets = []
        lifetime_budgets = []
        
        for campaign in campaigns:
            if 'daily_budget' in campaign and campaign['daily_budget']:
                daily_budget = float(campaign['daily_budget'])
                daily_budgets.append(daily_budget)
                total_budget += daily_budget * 30  # Estimativa mensal
            
            if 'lifetime_budget' in campaign and campaign['lifetime_budget']:
                lifetime_budget = float(campaign['lifetime_budget'])
                lifetime_budgets.append(lifetime_budget)
                total_budget += lifetime_budget
        
        budget_utilization = (total_spent / total_budget * 100) if total_budget > 0 else 0
        
        # Detectar campanhas com budget próximo do limite
        campaigns_near_limit = []
        for campaign in campaigns:
            spend = float(campaign.get('spend', 0))
            budget = float(campaign.get('daily_budget', 0) or campaign.get('lifetime_budget', 0))
            
            if budget > 0 and (spend / budget) > 0.9:
                campaigns_near_limit.append({
                    "name": campaign.get('campaign_name'),
                    "utilization": (spend / budget * 100)
                })
        
        return {
            "total_budget_allocated": total_budget,
            "budget_utilization": budget_utilization,
            "campaigns_near_budget_limit": campaigns_near_limit,
            "daily_budgets_count": len(daily_budgets),
            "lifetime_budgets_count": len(lifetime_budgets),
            "avg_daily_budget": sum(daily_budgets) / len(daily_budgets) if daily_budgets else 0
        }

    def _performance_analysis(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Análise focada em performance"""
        
        # Calcular benchmarks
        ctrs = [float(c.get('ctr', 0)) for c in campaigns if c.get('ctr')]
        cpcs = [float(c.get('cpc', 0)) for c in campaigns if c.get('cpc')]
        
        avg_ctr_benchmark = sum(ctrs) / len(ctrs) if ctrs else 0
        avg_cpc_benchmark = sum(cpcs) / len(cpcs) if cpcs else 0
        
        # Identificar outliers (performance excepcional ou ruim)
        high_performers = []
        low_performers = []
        
        for campaign in campaigns:
            ctr = float(campaign.get('ctr', 0))
            
            if ctr > avg_ctr_benchmark * 1.5:  # 50% acima da média
                high_performers.append(campaign)
            elif ctr < avg_ctr_benchmark * 0.5 and ctr > 0:  # 50% abaixo da média
                low_performers.append(campaign)
        
        return {
            "ctr_benchmark": avg_ctr_benchmark,
            "cpc_benchmark": avg_cpc_benchmark,
            "high_performers": high_performers,
            "low_performers": low_performers,
            "performance_variance": max(ctrs) - min(ctrs) if ctrs else 0
        }

    def _comparison_analysis(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Análise comparativa entre campanhas"""
        
        if len(campaigns) < 2:
            return {"comparison_available": False}
        
        # Comparar top 3 vs bottom 3
        sorted_by_spend = sorted(
            campaigns, 
            key=lambda x: float(x.get('spend', 0)), 
            reverse=True
        )
        
        top_spenders = sorted_by_spend[:3]
        
        sorted_by_ctr = sorted(
            campaigns,
            key=lambda x: float(x.get('ctr', 0)),
            reverse=True
        )
        
        top_performers = sorted_by_ctr[:3]
        
        return {
            "comparison_available": True,
            "top_spenders": top_spenders,
            "top_performers": top_performers,
            "spend_concentration": sum(float(c.get('spend', 0)) for c in top_spenders) / 
                                  sum(float(c.get('spend', 0)) for c in campaigns) * 100
        }

    def _anomaly_detection(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detecta anomalias nas campanhas"""
        
        anomalies = []
        
        for campaign in campaigns:
            issues = []
            
            # CTR muito baixo
            ctr = float(campaign.get('ctr', 0))
            if ctr > 0 and ctr < 0.5:  # Menos de 0.5%
                issues.append("CTR muito baixo (< 0.5%)")
            
            # CPC muito alto
            cpc = float(campaign.get('cpc', 0))
            if cpc > 10:  # Mais de R$ 10 por clique
                issues.append("CPC elevado (> R$ 10)")
            
            # Gasto sem resultados
            spend = float(campaign.get('spend', 0))
            clicks = int(campaign.get('clicks', 0))
            if spend > 100 and clicks == 0:
                issues.append("Gasto sem cliques")
            
            # Frequência muito alta (se disponível)
            frequency = float(campaign.get('frequency', 0))
            if frequency > 5:
                issues.append(f"Frequência alta ({frequency:.1f})")
            
            if issues:
                anomalies.append({
                    "campaign_name": campaign.get('campaign_name'),
                    "campaign_id": campaign.get('campaign_id'),
                    "issues": issues
                })
        
        return {
            "anomalies_detected": len(anomalies) > 0,
            "anomalies": anomalies,
            "total_issues": sum(len(a["issues"]) for a in anomalies)
        }

    def _generate_insights(
        self,
        campaigns: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        intent: Dict[str, Any],
        user_query: str
    ) -> str:
        """Gera insights personalizados baseados na análise e intenção"""
        
        if not campaigns or not analysis:
            return "❌ Não há dados suficientes para gerar insights."
        
        # Usar LLM se disponível para insights mais sofisticados
        if self.llm:
            return self._generate_insights_with_llm(
                campaigns, 
                analysis, 
                intent, 
                user_query
            )
        
        # Fallback: Geração baseada em templates
        return self._generate_insights_template(campaigns, analysis, intent)

    def _generate_insights_with_llm(
        self,
        campaigns: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        intent: Dict[str, Any],
        user_query: str
    ) -> str:
        """Gera insights usando LLM"""
        
        try:
            # Preparar contexto
            campaign_summary = "\n".join([
                f"- **{c.get('campaign_name', 'N/A')}**: "
                f"Gasto: R${float(c.get('spend', 0)):.2f}, "
                f"CTR: {float(c.get('ctr', 0))*100:.2f}%, "
                f"Cliques: {int(c.get('clicks', 0)):,}"
                for c in campaigns[:5]  # Limitar a 5 para não exceder tokens
            ])
            
            analysis_summary = "\n".join([
                f"- {key.replace('_', ' ').title()}: {value}"
                for key, value in analysis.items()
                if not isinstance(value, (list, dict))
            ])
            
            prompt = ChatPromptTemplate.from_messages([
                ("system",
                 "Você é um especialista em análise de campanhas de Meta Ads. "
                 "Sua tarefa é analisar dados e gerar insights ACIONÁVEIS em formato Markdown. "
                 "Seja conciso, objetivo e focado em recomendações práticas. "
                 "Use emojis para tornar a leitura mais agradável."),
                ("user",
                 f"**Query do usuário:** {user_query}\n\n"
                 f"**Tipo de análise solicitada:** {intent['type']}\n\n"
                 f"**Resumo das Campanhas:**\n{campaign_summary}\n\n"
                 f"**Análise:**\n{analysis_summary}\n\n"
                 "Gere um relatório focado na solicitação do usuário com:\n"
                 "1. Resumo executivo (2-3 linhas)\n"
                 "2. Principais descobertas\n"
                 "3. Recomendações acionáveis\n"
                 "4. Próximos passos sugeridos")
            ])
            
            chain = prompt | self.llm
            response = chain.invoke({})
            
            return response.content
            
        except Exception as e:
            print(f"⚠️ Erro ao gerar insights com LLM: {e}")
            return self._generate_insights_template(campaigns, analysis, intent)

    def _generate_insights_template(
        self,
        campaigns: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        intent: Dict[str, Any]
    ) -> str:
        """Gera insights usando templates (fallback)"""
        
        intent_type = intent.get("type", "overview")
        
        lines = [f"# 📊 Análise de Campanhas - {intent_type.title()}\n"]
        
        # Visão geral
        lines.extend([
            "## 📈 Resumo Executivo",
            f"- **Total Investido:** R$ {analysis.get('total_spend', 0):,.2f}",
            f"- **Campanhas Ativas:** {analysis.get('active_campaigns', 0)} de {analysis.get('total_campaigns', 0)}",
            f"- **CTR Médio:** {analysis.get('avg_ctr', 0):.2f}%",
            f"- **CPC Médio:** R$ {analysis.get('avg_cpc', 0):.2f}",
            ""
        ])
        
        # Conteúdo específico por tipo
        if intent_type == "budget":
            lines.extend(self._format_budget_insights(analysis))
        elif intent_type == "performance":
            lines.extend(self._format_performance_insights(analysis))
        elif intent_type == "anomaly":
            lines.extend(self._format_anomaly_insights(analysis))
        elif intent_type == "comparison":
            lines.extend(self._format_comparison_insights(analysis))
        
        # Recomendações
        lines.extend([
            "",
            "## 💡 Recomendações",
            *self._generate_recommendations(analysis, intent_type)
        ])
        
        return "\n".join(lines)

    def _format_budget_insights(self, analysis: Dict) -> List[str]:
        """Formata insights de orçamento"""
        lines = [
            "## 💰 Análise de Orçamento",
            f"- **Orçamento Total:** R$ {analysis.get('total_budget_allocated', 0):,.2f}",
            f"- **Utilização:** {analysis.get('budget_utilization', 0):.1f}%",
            ""
        ]
        
        near_limit = analysis.get('campaigns_near_budget_limit', [])
        if near_limit:
            lines.append("### ⚠️ Campanhas Próximas do Limite:")
            for camp in near_limit:
                lines.append(f"- {camp['name']}: {camp['utilization']:.1f}% utilizado")
        
        return lines

    def _format_performance_insights(self, analysis: Dict) -> List[str]:
        """Formata insights de performance"""
        lines = [
            "## 🎯 Análise de Performance",
            f"- **CTR Benchmark:** {analysis.get('ctr_benchmark', 0)*100:.2f}%",
            f"- **CPC Benchmark:** R$ {analysis.get('cpc_benchmark', 0):.2f}",
            ""
        ]
        
        high_performers = analysis.get('high_performers', [])
        if high_performers:
            lines.append("### ✨ Destaques (Performance Acima da Média):")
            for camp in high_performers[:3]:
                lines.append(f"- {camp.get('campaign_name')}: CTR {float(camp.get('ctr', 0))*100:.2f}%")
        
        return lines

    def _format_anomaly_insights(self, analysis: Dict) -> List[str]:
        """Formata insights de anomalias"""
        anomalies = analysis.get('anomalies', [])
        
        if not anomalies:
            return ["## ✅ Análise de Anomalias", "Nenhuma anomalia detectada. Campanhas operando normalmente."]
        
        lines = [
            "## ⚠️ Anomalias Detectadas",
            f"**Total de problemas encontrados:** {analysis.get('total_issues', 0)}",
            ""
        ]
        
        for anomaly in anomalies:
            lines.append(f"### 🔍 {anomaly['campaign_name']}")
            for issue in anomaly['issues']:
                lines.append(f"- ❌ {issue}")
            lines.append("")
        
        return lines

    def _format_comparison_insights(self, analysis: Dict) -> List[str]:
        """Formata insights comparativos"""
        if not analysis.get('comparison_available'):
            return ["## 📊 Comparação", "Não há campanhas suficientes para comparação."]
        
        lines = [
            "## 📊 Comparação de Campanhas",
            f"- **Concentração de Budget:** {analysis.get('spend_concentration', 0):.1f}% nos top 3",
            ""
        ]
        
        top_spenders = analysis.get('top_spenders', [])
        if top_spenders:
            lines.append("### 💸 Maiores Investimentos:")
            for camp in top_spenders:
                lines.append(f"- {camp.get('campaign_name')}: R$ {float(camp.get('spend', 0)):,.2f}")
        
        return lines

    def _generate_recommendations(self, analysis: Dict, intent_type: str) -> List[str]:
        """Gera recomendações baseadas na análise"""
        recommendations = []
        
        # Recomendações baseadas em budget
        utilization = analysis.get('budget_utilization', 0)
        if utilization > 90:
            recommendations.append("⚠️ Orçamento quase esgotado. Considere aumentar o budget ou pausar campanhas de baixo desempenho.")
        elif utilization < 50:
            recommendations.append("📈 Orçamento subutilizado. Considere aumentar lances ou expandir segmentação.")
        
        # Recomendações baseadas em performance
        avg_ctr = analysis.get('avg_ctr', 0)
        if avg_ctr < 1:
            recommendations.append("🎨 CTR baixo. Teste novos criativos ou revise a segmentação do público.")
        
        # Recomendações sobre anomalias
        if analysis.get('anomalies_detected'):
            recommendations.append("🔧 Anomalias detectadas. Revise as campanhas problemáticas imediatamente.")
        
        if not recommendations:
            recommendations.append("✅ Campanhas operando dentro dos parâmetros esperados. Continue monitorando.")
        
        return recommendations

    def _handle_connection_error(self) -> Dict[str, Any]:
        """Trata erro de conexão"""
        return {
            "messages": [
                AIMessage(
                    content=f"❌ **Erro de Conexão com Meta Ads API**\n\n"
                           f"**Detalhes:** {self.connection_error_message}\n\n"
                           f"Por favor, verifique:\n"
                           f"• ACCESS_TOKEN configurado corretamente\n"
                           f"• ACCOUNT_ID válido\n"
                           f"• Permissões da conta\n"
                           f"• Status da API do Meta"
                )
            ],
            "campaigns_data": [],
            "analysis_results": {}
        }

    def _handle_fetch_error(self, error: Exception) -> Dict[str, Any]:
        """Trata erro ao buscar dados"""
        return {
            "messages": [
                AIMessage(
                    content=f"❌ **Erro ao buscar dados das campanhas**\n\n"
                           f"**Erro:** {str(error)}\n\n"
                           f"Tente novamente em alguns instantes."
                )
            ],
            "campaigns_data": [],
            "analysis_results": {}
        }

    def _handle_no_data(self, user_query: str) -> Dict[str, Any]:
        """Trata ausência de dados"""
        
        # Verificar se usuário quer criar campanha
        create_keywords = ["criar", "nova", "novo", "planejar"]
        wants_to_create = any(keyword in user_query.lower() for keyword in create_keywords)
        
        message = "ℹ️ **Nenhuma campanha ativa encontrada**\n\n"
        
        if wants_to_create:
            message += ("Vejo que você quer criar uma campanha! "
                       "Posso ajudar você a planejar uma estratégia completa.\n\n"
                       "Me conte:\n"
                       "• Qual produto/serviço deseja promover?\n"
                       "• Qual é o objetivo principal?\n"
                       "• Qual é o orçamento disponível?")
        else:
            message += ("Não há campanhas ativas para analisar no momento.\n\n"
                       "Posso ajudar você a:\n"
                       "• Criar uma nova campanha\n"
                       "• Planejar uma estratégia de marketing\n"
                       "• Configurar campanhas otimizadas")
        
        return {
            "messages": [AIMessage(content=message)],
            "campaigns_data": [],
            "analysis_results": {}
        }