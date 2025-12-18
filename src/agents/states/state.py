"""
Definição dos estados compartilhados entre os agentes, otimizada para um fluxo de
trabalho de orquestração com dados estruturados.
"""
from typing import Dict, Any, List, Optional, Literal
from langgraph.graph import MessagesState
from .schemas import (
    SessionInfo,
    ModificationRequest,
    ValidationStatus,
    PrerequisitesCheck,
    ExecutionProgress,
    UserNotification,
    CheckpointData,
    RollbackPlan,
    CachedResult,
    WorkflowContext,
    DraftMode
)

class AgentState(MessagesState):
    """
    Estado compartilhado entre todos os agentes. Serve como a memória e o contexto
    para a execução de tarefas complexas, desde a análise até a execução.
    """
    
    # --- Contexto Geral e do Usuário ---
    session_info: Optional[SessionInfo]
    # Exemplo: {"user_id": "...", "username": "...", "conversation_id": "..."}
    
    ad_account_id: Optional[str]
    # ID da conta de anúncios ativa para esta sessão/execução.
    # Garante que todas as operações sejam feitas na conta correta.
    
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

    modification_request: Optional[ModificationRequest]
    # Uma solicitação ESTRUTURADA para modificar uma campanha, adset ou anúncio.
    
    # === DADOS PARA O SOCIAL MEDIA AGENT ===
    # Gerencia dúvidas e extração de dados de posts e resultados de redes sociais.

    social_media_query: Optional[str]
    # A pergunta específica do usuário sobre dados de redes sociais.
    # Ex: "Qual foi o alcance do nosso último post no Instagram?"

    social_media_results: Optional[Dict[str, Any]]
    # Os dados estruturados retornados pelo SocialMediaAgent.
    # Ex: {"post_id": "...", "reach": 10500, "likes": 320, "comments": 15}
    
    # === ESTADOS DE VALIDAÇÃO E PRÉ-REQUISITOS ===
    # Melhoram a robustez verificando condições antes de operações custosas.
    
    validation_status: Optional[ValidationStatus]
    # Status de validação de dados e operações.
    
    prerequisites_check: Optional[PrerequisitesCheck]
    # Verificação de pré-requisitos antes de executar operações.
    
    # === ESTADOS DE PROGRESSO E FEEDBACK ===
    # Permitem feedback em tempo real para operações longas.
    
    execution_progress: Optional[ExecutionProgress]
    # Progresso da execução atual.
    
    user_notifications: Optional[List[UserNotification]]
    # Lista de notificações para o usuário.
    
    # === ESTADOS DE RECUPERAÇÃO E CHECKPOINT ===
    # Permitem retomar execução após falha sem refazer tudo.
    
    checkpoint_data: Optional[CheckpointData]
    # Dados de checkpoint para recuperação.
    
    rollback_plan: Optional[RollbackPlan]
    # Plano de rollback em caso de falha.
    
    # === ESTADOS DE CACHE E OTIMIZAÇÃO ===
    # Evitam chamadas repetidas à API.
    
    cached_results: Optional[CachedResult]
    # Resultados em cache.
    
    # === ESTADOS DE WORKFLOW AVANÇADO ===
    # Permitem workflows mais complexos e rastreamento de contexto.
    
    workflow_context: Optional[WorkflowContext]
    # Contexto do workflow atual.
    
    draft_mode: Optional[DraftMode]
    # Modo de rascunho para salvar trabalho em progresso.
    
    # --- Campos removidos/substituídos da versão anterior ---
    # campaign_plan: Substituído por 'structured_plan_json' para clareza.
    # campaign_plan_id: O ID agora faz parte do 'structured_plan_json'.
    # ad_modification_request: Renomeado para 'modification_request' e com estrutura definida.
    # campaign_creation_request: Redundante, o 'structured_plan_json' já é a requisição.
    # pending_user_requests: Removido para favorecer um fluxo mais automatizado.
    # execution_status: Substituído por 'execution_log' para mais detalhes.
    # user_id, username, etc.: Movidos para dentro de 'session_info' para organização.