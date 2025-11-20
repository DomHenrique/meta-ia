"""
Definição dos estados compartilhados entre os agentes, otimizada para um fluxo de
trabalho de orquestração com dados estruturados.
"""
from typing import Dict, Any, List, Optional, Literal
from langgraph.graph import MessagesState

class AgentState(MessagesState):
    """
    Estado compartilhado entre todos osentes. Serve como a memória e o contexto
    para a execução de tarefas complexas, desde a análise até a execução.
    """
    
    # --- Contexto Geral e do Usuário ---
    session_info: Optional[Dict[str, Any]]
    # Exemplo: {"user_id": "...", "username": "...", "conversation_id": "..."}
    
    # --- Roteamento e Controle de Fluxo ---
    next_agent: Optional[str]
    # Determina o próximo nó a ser executado no grafo.

    request_analysis: Optional[bool]
    # Flag para solicitar análise adicional dos resultados.

    plan_approved: Optional[bool]
    # Flag que indica se o usuário aprovou o plano de campanha proposto pelo Planner.
    # True para aprovado, False para rejeitado.

    execution_success: Optional[bool]
    # Flag que indica se o ExecutorAgent concluiu a tarefa com sucesso.
    # Usado para decidir se o fluxo deve terminar ou voltar ao Planner para correção.

    # === DADOS PARA O INSIGHTS AGENT ===
    # Mantém os dados de campanhas existentes para análise.
    
    campaigns_data: Optional[List[Dict[str, Any]]]
    # Lista de resumos de campanhas ativas na conta.

    analysis_results: Optional[Dict[str, Any]]
    # Análise agregada produzida pelo InsightsAgent.

    # === DADOS PARA O FLUXO DE PLANEJAMENTO E EXECUÇÃO ===
    # Gerencia a criação de novas campanhas desde o plano até o resultado.

    structured_plan_json: Optional[Dict[str, Any]]
    # **CAMPO CRÍTICO**: O plano de campanha ESTRUTURADO (JSON) gerado pelo PlannerAgent.
    # Este é o "contrato de dados" que o ExecutorAgent irá consumir.
    # Exemplo: {"plan_id": "...", "campaign_name": "...", "objective": "...", "ad_sets": [...]}

    execution_log: Optional[List[str]]
    # Um log detalhado, passo a passo, gerado pelo ExecutorAgent.
    # Cada entrada na lista é uma etapa da execução (sucesso ou falha).
    # Ex: ["Etapa 1: Campanha criada com ID 123", "Etapa 2: Adset 'Remarketing' criado com ID 456"]

    # === DADOS PARA O FLUXO DE MODIFICAÇÃO ===
    # Gerencia solicitações diretas para modificar entidades existentes.

    modification_request: Optional[Dict[str, Any]]
    # Uma solicitação ESTRUTURADA para modificar uma campanha, adset ou anúncio.
    # Estrutura esperada:
    # {
    #   "entity_type": Literal["campaign", "adset", "ad"],
    #   "entity_id": str,
    #   "changes": Dict[str, Any]  # ex: {"status": "PAUSED", "daily_budget": 5000}
    # }
    
    # === DADOS PARA O SOCIAL MEDIA AGENT ===
    # Gerencia dúvidas e extração de dados de posts e resultados de redes sociais.

    social_media_query: Optional[str]
    # A pergunta específica do usuário sobre dados de redes sociais.
    # Ex: "Qual foi o alcance do nosso último post no Instagram?"

    social_media_results: Optional[Dict[str, Any]]
    # Os dados estruturados retornados pelo SocialMediaAgent.
    # Ex: {"post_id": "...", "reach": 10500, "likes": 320, "comments": 15}
    
    # --- Campos removidos/substituídos da versão anterior ---
    # campaign_plan: Substituído por 'structured_plan_json' para clareza.
    # campaign_plan_id: O ID agora faz parte do 'structured_plan_json'.
    # ad_modification_request: Renomeado para 'modification_request' e com estrutura definida.
    # campaign_creation_request: Redundante, o 'structured_plan_json' já é a requisição.
    # pending_user_requests: Removido para favorecer um fluxo mais automatizado.
    # execution_status: Substituído por 'execution_log' para mais detalhes.
    # user_id, username, etc.: Movidos para dentro de 'session_info' para organização.