"""
Insights Agent - Generates actionable insights from campaign performance data.
It retrieves detailed information about active campaigns, ad sets, and ads,
analyzes key metrics, and provides a summary of performance, including budget status.
"""

from typing import Dict, Any, List, Optional
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from src.agents.states.state import AgentState
from src.config.settings import Settings

# Importar ferramentas de forma segura e centralizada
try:
    from src.agents.tools.campaign_tools import campaign_tool
    from src.agents.tools.ad_tools import ad_tool, ad_set_tool
    TOOLS_AVAILABLE = True
except ImportError as e:
    print(f"Erro ao importar ferramentas de campanha ou anúncio: {e}. Algumas funcionalidades podem estar indisponíveis.")
    TOOLS_AVAILABLE = False
    campaign_tool = None
    ad_tool = None
    ad_set_tool = None

class InsightsAgent:
    """
    Agente especializado em analisar e gerar insights acionáveis sobre campanhas
    ativas na conta de anúncios. Ele coleta dados de campanhas, conjuntos de anúncios
    e anúncios, analisa métricas chave e fornece um resumo de desempenho.
    """

    def __init__(self):
        self.name = "insights_agent"
        self.settings = Settings()

        # Inicializar modelo LLM se OpenAI estiver configurada
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            try:
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",  # Modelo mais econômico e rápido
                    temperature=0.3,
                    max_tokens=500 # Limitar tokens para respostas concisas
                )
            except Exception as e:
                print(f"Erro ao inicializar ChatOpenAI: {e}")

        # Testar conexão com a API do Meta Ads
        self.api_connection_status, self.connection_error_message = self._test_api_connection()

    def _test_api_connection(self) -> tuple[bool, Optional[str]]:
        """
        Testa a conexão com a API do Meta Ads.
        Retorna um booleano indicando o status da conexão e uma mensagem de erro, se houver.
        """
        if not TOOLS_AVAILABLE or not campaign_tool or not hasattr(campaign_tool, 'meta_api'):
            return False, "Ferramentas de campanha não inicializadas corretamente."
        
        try:
            meta_api = campaign_tool.meta_api
            if meta_api.test_connection():
                return True, None
            else:
                # Tenta obter uma mensagem de erro mais específica da API se possível
                error_details = getattr(meta_api, 'last_error_message', 'Conexão falhou sem mensagem detalhada.')
                return False, f"Falha ao conectar à API do Meta Ads: {error_details}"
        except Exception as e:
            return False, f"Exceção ao testar conexão com a API do Meta Ads: {e}"

    def _get_api_connection_details(self) -> Dict[str, Any]:
        """
        Obtém detalhes da conexão com a API do Meta Ads.
        Retorna um dicionário com o status da conexão e detalhes do erro, se houver.
        """
        if not TOOLS_AVAILABLE or not campaign_tool or not hasattr(campaign_tool, 'meta_api'):
            return {"connected": False, "error": "Ferramentas de campanha não inicializadas.", "details": ""}
            
        try:
            meta_api = campaign_tool.meta_api
            # Reutiliza o teste de conexão para obter status e erro
            connected, error_message = self._test_api_connection() 
            
            details = {}
            if not connected and error_message:
                details["error"] = error_message
            
            # Adicionar outros detalhes de conexão se disponíveis (ex: account_id, api_version)
            if hasattr(meta_api, 'selected_account_id') and meta_api.selected_account_id:
                details["selected_account_id"] = meta_api.selected_account_id
            
            return {"connected": connected, "error": error_message if not connected else None, "details": details}
        except Exception as e:
            return {"connected": False, "error": f"Exceção ao obter detalhes da conexão: {e}", "details": {}}

    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Executa o agente para coletar, analisar e apresentar insights sobre campanhas.
        
        Args:
            state (AgentState): O estado atual da execução, contendo mensagens e outros dados.
            
        Returns:
            Dict[str, Any]: Um dicionário contendo as mensagens a serem respondidas ao usuário
                            e quaisquer outros dados relevantes para o próximo estado.
        """
        messages_from_user = state.get("messages", [])
        user_query = ""
        if messages_from_user:
            # Pegar a última mensagem humana para entender a intenção do usuário
            for msg in reversed(messages_from_user):
                if isinstance(msg, HumanMessage) and hasattr(msg, 'content'):
                    user_query = msg.content
                    break
        
        # 1. Verificar conexão com a API
        if not self.api_connection_status:
            connection_details = self._get_api_connection_details()
            error_message = connection_details.get("error", "Erro desconhecido na conexão.")
            
            response_content = f"Não foi possível conectar à API do Meta Ads. Por favor, verifique as configurações.\n\nDetalhes do erro: {error_message}\n\n"
            response_content += "Certifique-se de que as credenciais (ACCESS_TOKEN, ACCOUNT_ID) estejam corretamente configuradas no arquivo `.env`."
            
            return {
                "messages": [AIMessage(content=response_content)],
                "campaigns_data": [],
                "analysis_results": {}
            }

        # 2. Buscar dados das campanhas
        campaigns_data: List[Dict[str, Any]] = []
        try:
            if TOOLS_AVAILABLE and campaign_tool:
                campaigns_data = campaign_tool.get_campaigns_summary() # Assume que esta tool retorna um resumo útil
            else:
                return {
                    "messages": [AIMessage(content="Desculpe, as ferramentas necessárias para acessar os dados das campanhas não foram carregadas corretamente. Por favor, verifique a configuração do sistema.")],
                    "campaigns_data": [],
                    "analysis_results": {}
                }
        except Exception as e:
            return {
                "messages": [AIMessage(content=f"Ocorreu um erro ao tentar buscar os dados das campanhas: {e}. Por favor, tente novamente mais tarde.")],
                "campaigns_data": [],
                "analysis_results": {}
            }

        # 3. Verificar se há dados e responder apropriadamente
        if not campaigns_data:
            response_content = "Não encontrei dados de campanhas ativas para analisar nesta conta."
            
            # Oferecer ajuda para criação se a pergunta do usuário sugerir interesse em campanhas
            explicit_analysis_keywords = [
                "analisar", "relatorio", "dados", "metricas",
                "performance", "desempenho", "resultado", "resultados", 
                "ver", "consultar", "status", "situacao", "relatar", "mostrar",
                "saldo", "budget", "verba", "investimento", "investido", "gasto",
                "campanha", "campanhas", "anuncios", "anuncio", "conjunto de anuncios"
            ]
            if any(keyword in user_query.lower() for keyword in explicit_analysis_keywords):
                response_content += "\n\nSe você deseja criar uma nova campanha, posso ajudá-lo a planejar uma estrutura completa. Basta me dizer qual produto ou serviço você deseja promover e qual é o objetivo principal."
            else:
                response_content += "\n\nSe precisar de ajuda para entender métricas ou resultados, me diga!"
            
            return {
                "messages": [AIMessage(content=response_content)],
                "campaigns_data": [],
                "analysis_results": {}
            }

        # 4. Analisar dados das campanhas
        analysis_results = self._analyze_campaigns(campaigns_data)
        
        # 5. Gerar insights formatados
        insights_message = self._generate_insights(campaigns_data, analysis_results)
        
        return {
            "messages": [AIMessage(content=insights_message)],
            "campaigns_data": campaigns_data,
            "analysis_results": analysis_results
        }

    def _analyze_campaigns(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Realiza uma análise básica das métricas agregadas das campanhas.
        """
        if not campaigns:
            return {}
        
        total_spend = sum(float(c.get('spend', 0)) for c in campaigns)
        total_clicks = sum(int(c.get('clicks', 0)) for c in campaigns)
        total_impressions = sum(int(c.get('impressions', 0)) for c in campaigns)
        
        # Calcula CPC e CTR com base nos totais para uma visão geral
        avg_cpc_overall = total_spend / total_clicks if total_clicks > 0 else 0.0
        avg_ctr_overall = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0.0
        
        # Identificar campanhas com melhor e pior CTR para feedback rápido
        # Considera CTR como um indicador chave de performance aqui
        sorted_campaigns_by_ctr = sorted(campaigns, key=lambda x: float(x.get('ctr', 0.0)), reverse=True)
        
        best_campaign_by_ctr = sorted_campaigns_by_ctr[0] if sorted_campaigns_by_ctr else None
        worst_campaign_by_ctr = sorted_campaigns_by_ctr[-1] if sorted_campaigns_by_ctr else None
        
        # Informações sobre verba (considerando diferentes tipos de orçamento)
        total_budget_allocated = 0
        budget_spent = total_spend
        active_campaigns_count = sum(1 for c in campaigns if c.get('status', '').upper() == 'ACTIVE')
        
        for campaign in campaigns:
            # Sumariza orçamentos diários e totais se disponíveis
            if 'daily_budget' in campaign:
                total_budget_allocated += float(campaign.get('daily_budget', 0)) * 30 # Estimativa mensal
            elif 'budget' in campaign: # Orçamento total para lifetime budget
                total_budget_allocated += float(campaign.get('budget', 0))
        
        return {
            "total_spend": total_spend,
            "total_clicks": total_clicks,
            "total_impressions": total_impressions,
            "avg_cpc_overall": avg_cpc_overall,
            "avg_ctr_overall": avg_ctr_overall,
            "best_campaign_by_ctr": best_campaign_by_ctr,
            "worst_campaign_by_ctr": worst_campaign_by_ctr,
            "active_campaigns_count": active_campaigns_count,
            "total_budget_allocated_estimated": total_budget_allocated, # Estimativa
            "budget_spent": budget_spent,
            "spend_vs_budget_ratio": budget_spent / total_budget_allocated if total_budget_allocated > 0 else 0
        }
    
    def _generate_insights(self, campaigns: List[Dict[str, Any]], analysis: Dict[str, Any]) -> str:
        """
        Gera insights formatados sobre o desempenho das campanhas.
        Utiliza o LLM para insights mais elaborados se disponível.
        """
        if not campaigns or not analysis:
            return "Não há dados suficientes para gerar insights."
        
        # Se OpenAI estiver disponível e configurado, usar LLM para gerar insights mais sofisticados
        if self.llm:
            try:
                # Preparar os dados para o LLM de forma mais legível
                campaign_data_str = "\n".join([
                    f"- **{c.get('campaign_name', 'N/A')}** (ID: {c.get('campaign_id', 'N/A')}, Status: {c.get('status', 'N/A')}, Objetivo: {c.get('objective', 'N/A')}): "
                    f"Investimento: R${float(c.get('spend', 0)):.2f}, Impressões: {int(c.get('impressions', 0)):,}, Cliques: {int(c.get('clicks', 0)):,}, CTR: {float(c.get('ctr', 0.0))*100:.2f}%"
                    for c in campaigns
                ])
                
                analysis_str = "\n".join([f"  - {key.replace('_', ' ').title()}: {value}" for key, value in analysis.items()])
                
                prompt_template = ChatPromptTemplate.from_messages([
                    ("system", 
                     "Você é um especialista em análise de campanhas de marketing digital (Meta Ads). "
                     "Sua tarefa é analisar os dados fornecidos e gerar um relatório conciso e acionável em formato Markdown. "
                     "Destaque os principais pontos de atenção, sucessos e sugestões de otimização. "
                     "A resposta deve ser clara, objetiva e focada em métricas de performance e orçamento."),
                    ("user", 
                     "## Dados das Campanhas Ativas:\n{campaign_data}\n\n"
                     "## Análise Agregada:\n{analysis_data}\n\n"
                     "Por favor, gere um resumo de insights acionáveis e estratégicos baseado nos dados acima. Inclua "
                     "uma visão geral, destaques de performance (melhores e piores exemplos se aplicável), e considerações sobre orçamento/verba.")
                ])
                
                chain = prompt_template | self.llm
                response = chain.invoke({
                    "campaign_data": campaign_data_str,
                    "analysis_data": analysis_str
                })
                
                return response.content
            except Exception as e:
                print(f"Erro ao usar LLM para gerar insights: {e}")
                # Fallback para geração padrão se o LLM falhar
        
        # Geração padrão de insights (fallback sem LLM)
        insights_lines = ["# 📊 Resumo de Performance das Campanhas\n"]
        
        # Visão Geral
        insights_lines.append("## 📈 Visão Geral")
        insights_lines.append(f"- **Total Investido:** R$ {analysis.get('total_spend', 0):,.2f}")
        insights_lines.append(f"- **Total de Impressões:** {analysis.get('total_impressions', 0):,}")
        insights_lines.append(f"- **Total de Cliques:** {analysis.get('total_clicks', 0):,}")
        insights_lines.append(f"- **CTR Médio Geral:** {analysis.get('avg_ctr_overall', 0.0):.2f}%")
        insights_lines.append(f"- **CPC Médio Geral:** R$ {analysis.get('avg_cpc_overall', 0.0):,.2f}")
        insights_lines.append(f"- **Campanhas Ativas:** {analysis.get('active_campaigns_count', 0)}")
        insights_lines.append("")

        # Verba e Orçamento
        budget_spent = analysis.get("budget_spent", 0)
        total_budget_allocated = analysis.get("total_budget_allocated_estimated", 0)
        insights_lines.append("## 💰 Verba e Orçamento")
        if total_budget_allocated > 0:
            insights_lines.append(f"- **Orçamento Estimado Total:** R$ {total_budget_allocated:,.2f}")
            insights_lines.append(f"- **Valor Gasto:** R$ {budget_spent:,.2f}")
            insights_lines.append(f"- **Percentual Gasto:** {analysis.get('spend_vs_budget_ratio', 0.0) * 100:.2f}%")
            if analysis.get('spend_vs_budget_ratio', 0) > 1:
                insights_lines.append("  - Atenção: o gasto está acima do orçamento estimado.")
            elif analysis.get('spend_vs_budget_ratio', 0) < 0.8 and total_budget_allocated > 0:
                insights_lines.append("  - O gasto está abaixo do orçamento. Considere otimizar para maior performance.")
        else:
            insights_lines.append(f"- **Total Investido:** R$ {budget_spent:,.2f}")
            insights_lines.append("- Não foi possível estimar o orçamento total alocado.")
        insights_lines.append("")
        
        # Destaques
        best_campaign = analysis.get("best_campaign_by_ctr")
        worst_campaign = analysis.get("worst_campaign_by_ctr")
        
        if best_campaign:
            insights_lines.append("## ✨ Destaques de Performance")
            insights_lines.append(f"### 🎉 Campanha com Maior CTR:")
            insights_lines.append(f"- **Nome:** {best_campaign.get('campaign_name', 'N/A')} (ID: {best_campaign.get('campaign_id', 'N/A')})")
            insights_lines.append(f"- **CTR:** {float(best_campaign.get('ctr', 0.0))*100:.2f}%")
            insights_lines.append(f"- **Investimento:** R$ {float(best_campaign.get('spend', 0)):.2f}")
            insights_lines.append("")
        
        if worst_campaign and best_campaign != worst_campaign: # Evitar repetir se houver apenas uma campanha
            insights_lines.append("### ⚠️ Campanha com Menor CTR:")
            insights_lines.append(f"- **Nome:** {worst_campaign.get('campaign_name', 'N/A')} (ID: {worst_campaign.get('campaign_id', 'N/A')})")
            insights_lines.append(f"- **CTR:** {float(worst_campaign.get('ctr', 0.0))*100:.2f}%")
            insights_lines.append(f"- **Investimento:** R$ {float(worst_campaign.get('spend', 0)):.2f}")
            insights_lines.append("")
        
        # Detalhes de Campanhas Individuais
        insights_lines.append("## 📋 Detalhes das Campanhas")
        if campaigns:
            for campaign in campaigns:
                insights_lines.append(f"- **{campaign.get('campaign_name', 'N/A')}** (ID: {campaign.get('campaign_id', 'N/A')})")
                insights_lines.append(f"  - **Status:** {campaign.get('status', 'N/A')}")
                insights_lines.append(f"  - **Objetivo:** {campaign.get('objective', 'N/A')}")
                insights_lines.append(f"  - **Investimento:** R$ {float(campaign.get('spend', 0)):,.2f}")
                insights_lines.append(f"  - **Impressões:** {int(campaign.get('impressions', 0)):,}")
                insights_lines.append(f"  - **Cliques:** {int(campaign.get('clicks', 0)):,}")
                insights_lines.append(f"  - **CTR:** {float(campaign.get('ctr', 0.0))*100:.2f}%")
        else:
            insights_lines.append("Nenhuma campanha encontrada.")
        
        return "\n".join(insights_lines)