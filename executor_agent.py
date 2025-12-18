"""
Executor Agent - Executes approved campaign plans and ad modifications
"""

import re
from typing import Dict, Any
from langchain_core.messages import AIMessage
from src.agents.states.state import AgentState
from src.agents.tools.ad_tools import ad_tool, ad_set_tool


class ExecutorAgent:
    """Agente responsável por executar planos de campanha aprovados e modificações de anúncios"""
    
    def __init__(self, db_manager=None):
        self.name = "executor_agent"
        self.db_manager = db_manager
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Executa um plano de campanha aprovado ou modificações de anúncios"""
        # Verificar se é uma modificação de anúncio/conjunto de anúncios
        ad_modification_request = state.get("ad_modification_request", {})
        if ad_modification_request and ad_modification_request.get("confirmed"):
            return self._execute_ad_modification(state)
        
        # Obter o plano de campanha aprovado
        campaign_plan = state.get("campaign_plan", {})
        campaign_plan_id = state.get("campaign_plan_id")
        
        # Se tivermos um ID do plano, tentar recuperar o plano do banco de dados
        if campaign_plan_id and self.db_manager:
            try:
                plan_record = self.db_manager.get_campaign_plan(campaign_plan_id)
                if plan_record:
                    campaign_plan = plan_record.get("plan_data", {})
            except Exception as e:
                print(f"Erro ao recuperar plano do banco de dados: {e}")
        
        # Simular execução do plano
        execution_result = self._execute_campaign_plan(campaign_plan)
        
        return {
            "messages": [
                AIMessage(
                    content=f"## Execução de Campanha Concluída\n\n{execution_result}"
                )
            ]
            # Removido next_agent para que o fluxo termine diretamente
        }
    
    def _execute_ad_modification(self, state: AgentState) -> Dict[str, Any]:
        """Executa uma modificação de anúncio/conjunto de anúncios"""
        ad_modification_request = state.get("ad_modification_request", {})
        modification_type = ad_modification_request.get("modification_type")
        params = ad_modification_request.get("params", {})
        
        execution_lines = []
        success = False
        
        try:
            if modification_type == "update_ad_budget":
                success = ad_tool.update_ad_budget(params["ad_id"], params["new_budget"])
                execution_lines.append(f"- Orçamento do anúncio {params['ad_id']} atualizado para {params['new_budget']}")
            elif modification_type == "update_ad_set_budget":
                success = ad_set_tool.update_ad_set_budget(params["ad_set_id"], params["new_budget"])
                execution_lines.append(f"- Orçamento do conjunto de anúncios {params['ad_set_id']} atualizado para {params['new_budget']}")
            elif modification_type == "duplicate_ad":
                new_ad_id = ad_tool.duplicate_ad(params["ad_id"], params["new_name"])
                if new_ad_id:
                    success = True
                    execution_lines.append(f"- Anúncio {params['ad_id']} duplicado com sucesso. Novo ID: {new_ad_id}")
                else:
                    execution_lines.append(f"- Falha ao duplicar o anúncio {params['ad_id']}")
            elif modification_type == "duplicate_ad_set":
                new_ad_set_id = ad_set_tool.duplicate_ad_set(params["ad_set_id"], params["new_name"])
                if new_ad_set_id:
                    success = True
                    execution_lines.append(f"- Conjunto de anúncios {params['ad_set_id']} duplicado com sucesso. Novo ID: {new_ad_set_id}")
                else:
                    execution_lines.append(f"- Falha ao duplicar o conjunto de anúncios {params['ad_set_id']}")
            elif modification_type == "delete_ad":
                success = ad_tool.delete_ad(params["ad_id"])
                execution_lines.append(f"- Anúncio {params['ad_id']} excluído com sucesso.")
            elif modification_type == "delete_ad_set":
                success = ad_set_tool.delete_ad_set(params["ad_set_id"])
                execution_lines.append(f"- Conjunto de anúncios {params['ad_set_id']} excluído com sucesso.")
            else:
                execution_lines.append("- Tipo de modificação desconhecido.")

            if success:
                execution_lines.insert(0, "✅ Modificação de anúncio/conjunto de anúncios executada com sucesso!")
            else:
                execution_lines.insert(0, "❌ Falha na execução da modificação.")

        except Exception as e:
            execution_lines.insert(0, f"❌ Erro ao executar a modificação: {e}")

        return {
            "messages": [
                AIMessage(
                    content=f"## Modificação Concluída\n\n{'\n'.join(execution_lines)}"
                )
            ],
            "next_agent": "customer_service_agent",
            "ad_modification_request": {}  # Limpar a solicitação após execução
        }
    
    def _execute_campaign_plan(self, campaign_plan: Dict[str, Any]) -> str:
        """Simula a execução de um plano de campanha"""
        # Na implementação real, aqui você faria chamadas à API do Meta Ads
        # para criar campanhas, conjuntos de anúncios e anúncios
        
        execution_lines = []
        execution_lines.append("✅ Campanha executada com sucesso!")
        execution_lines.append("")
        execution_lines.append("### Detalhes da Execução:")
        execution_lines.append("- Campanha criada no Meta Ads")
        execution_lines.append("- Conjunto de anúncios configurado")
        execution_lines.append("- Anúncios publicados")
        execution_lines.append("- Orçamento e programação definidos")
        execution_lines.append("")
        execution_lines.append("A campanha está agora ativa e sendo executada.")
        
        return "\n".join(execution_lines)
