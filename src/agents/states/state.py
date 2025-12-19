"""
Definição dos estados compartilhados entre os agentes, otimizada para um fluxo de
trabalho de orquestração com dados estruturados.
"""
from typing import Dict, Any, List, Optional, Literal, Union
from pydantic import BaseModel, Field, ValidationError, field_validator
from langgraph.graph import MessagesState
import logging


class AgentState(MessagesState):
    """
    Estado compartilhado entre todos os agentes. Serve como a memória e o contexto
    para a execução de tarefas complexas, desde a análise até a execução.
    """

    # --- Contexto Geral e do Usuário ---
    session_info: Optional[Dict[str, Any]] = Field(default=None)
    # Exemplo: {"user_id": "...", "username": "...", "conversation_id": "..."}

    # --- Roteamento e Controle de Fluxo ---
    next_agent: Optional[str] = Field(default=None)
    # Determina o próximo nó a ser executado no grafo.

    request_analysis: Optional[bool] = Field(default=None)
    # Flag para solicitar análise adicional dos resultados.

    plan_approved: Optional[bool] = Field(default=None)
    # Flag que indica se o usuário aprovou o plano de campanha proposto pelo Planner.
    # True para aprovado, False para rejeitado.

    execution_success: Optional[bool] = Field(default=None)
    # Flag que indica se o ExecutorAgent concluiu a tarefa com sucesso.
    # Usado para decidir se o fluxo deve terminar ou voltar ao Planner para correção.

    # === DADOS PARA O INSIGHTS AGENT ===
    # Mantém os dados de campanhas existentes para análise.

    campaigns_data: Optional[List[Dict[str, Any]]] = Field(default=None)
    # Lista de resumos de campanhas ativas na conta.

    analysis_results: Optional[Dict[str, Any]] = Field(default=None)
    # Análise agregada produzida pelo InsightsAgent.

    # === DADOS PARA O FLUXO DE PLANEJAMENTO E EXECUÇÃO ===
    # Gerencia a criação de novas campanhas desde o plano até o resultado.

    campaign_plan_json: Optional[Dict[str, Any]] = Field(default=None)  # Renamed from structured_plan_json for clarity
    # **CAMPO CRÍTICO**: O plano de campanha ESTRUTURADO (JSON) gerado pelo PlannerAgent.
    # Este é o "contrato de dados" que o ExecutorAgent irá consumir.
    # Exemplo: {"plan_id": "...", "campaign_name": "...", "objective": "...", "ad_sets": [...]}

    execution_log: Optional[List[str]] = Field(default=None)
    # Um log detalhado, passo a passo, gerado pelo ExecutorAgent.
    # Cada entrada na lista é uma etapa da execução (sucesso ou falha).
    # Ex: ["Etapa 1: Campanha criada com ID 123", "Etapa 2: Adset 'Remarketing' criado com ID 456"]

    # === DADOS PARA O FLUXO DE MODIFICAÇÃO ===
    # Gerencia solicitações diretas para modificar entidades existentes.

    ad_modification_request: Optional[Dict[str, Any]] = Field(default=None)  # Renamed from modification_request for clarity
    # Uma solicitação ESTRUTURADA para modificar uma campanha, adset ou anúncio.
    # Estrutura esperada:
    # {
    #   "entity_type": Literal["campaign", "adset", "ad"],
    #   "entity_id": str,
    #   "changes": Dict[str, Any]  # ex: {"status": "PAUSED", "daily_budget": 5000}
    # }

    # === DADOS PARA O SOCIAL MEDIA AGENT ===
    # Gerencia dúvidas e extração de dados de posts e resultados de redes sociais.

    social_media_query: Optional[str] = Field(default=None)
    # A pergunta específica do usuário sobre dados de redes sociais.
    # Ex: "Qual foi o alcance do nosso último post no Instagram?"

    social_media_results: Optional[Dict[str, Any]] = Field(default=None)
    # Os dados estruturados retornados pelo SocialMediaAgent.
    # Ex: {"post_id": "...", "reach": 10500, "likes": 320, "comments": 15}

    # --- Campos removidos/substituídos da versão anterior ---
    # campaign_plan: Substituído por 'campaign_plan_json' para clareza.
    # campaign_plan_id: O ID agora faz parte do 'campaign_plan_json'.
    # ad_modification_request: Renomeado de 'modification_request' e com estrutura definida.
    # campaign_creation_request: Redundante, o 'campaign_plan_json' já é a requisição.
    # pending_user_requests: Removido para favorecer um fluxo mais automatizado.
    # execution_status: Substituído por 'execution_log' para mais detalhes.
    # user_id, username, etc.: Movidos para dentro de 'session_info' para organização.

    @classmethod
    def validate_field_types(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validação de tipos básicos para os campos do estado.
        """
        logger = logging.getLogger(__name__)
        validated_data = {}

        for field_name, field_value in data.items():
            if field_name in cls.__annotations__:
                expected_type = cls.__annotations__[field_name]
                # Faz validação básica de tipo
                if field_value is not None:
                    # Extrai o tipo real ignorando Optional
                    if hasattr(expected_type, '__args__') and len(expected_type.__args__) > 0:
                        actual_type = expected_type.__args__[0]  # Tipo dentro de Optional
                    else:
                        actual_type = expected_type

                    # Remove o Union wrapper se presente
                    if hasattr(actual_type, '__origin__') and actual_type.__origin__ is not Union:
                        actual_type = actual_type.__args__[0]  # Pegar o primeiro tipo da união

                    # Verificar tipo
                    if not isinstance(field_value, (type(None), actual_type)):
                        logger.warning(f"Tipo inválido para campo {field_name}: esperado {actual_type}, recebido {type(field_value)}")
                        # Converter se possível ou manter o valor
                        validated_data[field_name] = field_value
                    else:
                        validated_data[field_name] = field_value
                else:
                    validated_data[field_name] = field_value
            else:
                validated_data[field_name] = field_value

        return validated_data