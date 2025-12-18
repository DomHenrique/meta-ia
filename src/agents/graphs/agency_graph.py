import os
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.states.state import AgentState
from src.agents.nodes.message_classifier_agent import MessageClassifierAgent
from src.agents.nodes.customer_service_agent import CustomerServiceAgent
from src.agents.nodes.insights_agent import InsightsAgent
from src.agents.nodes.planner_agent import PlannerAgent
from src.agents.nodes.executor_agent import ExecutorAgent
from src.agents.nodes.social_media_agent import SocialMediaAgent

# === MELHORIAS DE DEBUG E RASTREABILIDADE ===
try:
    from src.agents.utils.logging_config import logger
    from src.agents.utils.debug_utils import create_debug_wrapper, StateInspector
    DEBUG_UTILS_AVAILABLE = True
except ImportError:
    print("⚠️ Debug utilities not available. Install dependencies.")
    DEBUG_UTILS_AVAILABLE = False
    logger = None

# === CONFIGURAÇÃO DE DEBUG E RASTREABILIDADE ===
# LangSmith tracing (apenas se API key estiver configurada)
if os.getenv("LANGSMITH_API_KEY"):
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGSMITH_PROJECT", "marketing-agency-agents")
    os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"
    if logger:
        logger.graph_logger.info("LangSmith tracing enabled")
else:
    if logger:
        logger.graph_logger.warning("LangSmith API key not found. Tracing disabled.")

def create_agent_graph(db_manager=None, enable_debug=True):
    """
    Cria o grafo de agentes com um fluxo de roteamento aprimorado.
    Agora, os agentes especialistas decidem o próximo passo (outro agente ou END).
    
    Args:
        db_manager: Gerenciador de banco de dados
        enable_debug: Se True, habilita debug detalhado e traces
    
    Returns:
        Grafo compilado (com debug wrapper se habilitado)
    """
    if logger:
        logger.graph_logger.info("Creating agent graph with specialized routing...")
    
    workflow = StateGraph(AgentState)

    # Instanciar agentes
    if logger:
        logger.graph_logger.info("Initializing agents...")
    
    message_classifier = MessageClassifierAgent()
    customer_service = CustomerServiceAgent()
    planner = PlannerAgent(db_manager=db_manager)
    executor = ExecutorAgent(db_manager=db_manager)
    social_media = SocialMediaAgent()
    insights = InsightsAgent()
    
    if logger:
        logger.graph_logger.info("All agents initialized successfully")

    # Adicionar nós
    workflow.add_node("message_classifier", message_classifier.run)
    workflow.add_node("customer_service", customer_service.run)
    workflow.add_node("planner", planner.run)
    workflow.add_node("executor", executor.run)
    workflow.add_node("social_media", social_media.run)
    workflow.add_node("insights", insights.run)

    # Entrada do grafo: sempre começa com o classificador de mensagens
    workflow.add_edge(START, "message_classifier")

    # O classificador de mensagens roteia para o agente inicial
    workflow.add_conditional_edges(
        "message_classifier",
        lambda state: state.get("next_agent", "__end__"),
        {
            "customer_service": "customer_service",
            "planner": "planner",
            "executor": "executor",
            "social_media": "social_media",
            "insights": "insights",
            "__end__": END, # Para casos onde o classificador decide finalizar
        },
    )

    # Roteamento condicional dos agentes especialistas
    # Cada agente especialista define o próximo passo (outro agente ou END)
    workflow.add_conditional_edges(
        "customer_service",
        lambda state: state.get("next_agent", "__end__"),
        {
            "planner": "planner",
            "__end__": END,
        }
    )

    workflow.add_conditional_edges(
        "planner",
        lambda state: state.get("next_agent", "__end__"),
        {
            "executor": "executor",
            "customer_service": "customer_service", # Em caso de rejeição com feedback
            "__end__": END,
        }
    )

    workflow.add_conditional_edges(
        "executor",
        lambda state: state.get("next_agent", "__end__"),
        {
            "planner": "planner", # Em caso de falha e necessidade de replanejamento
            "insights": "insights", # Para análise pós-execução
            "__end__": END,
        }
    )

    workflow.add_conditional_edges(
        "social_media",
        lambda state: state.get("next_agent", "__end__"),
        {
            "insights": "insights", # Para análise pós-publicação/coleta de dados
            "__end__": END,
        }
    )

    workflow.add_edge("insights", END) # Insights sempre finaliza após sua execução

    if logger:
        logger.graph_logger.info("Compiling graph...")

    compiled_graph = workflow.compile()
    
    # === APLICAR DEBUG WRAPPER SE HABILITADO ===
    if enable_debug and DEBUG_UTILS_AVAILABLE:
        if logger:
            logger.graph_logger.info("Applying debug wrapper...")
        compiled_graph = create_debug_wrapper(compiled_graph, enable_debug=True)
    
    if logger:
        logger.graph_logger.info("Graph created successfully")
    
    return compiled_graph


# EXPORTAÇÃO OBRIGATÓRIA PARA O DEV
# Por padrão, debug desabilitado em produção
# Para habilitar debug, use: app = create_agent_graph(enable_debug=True)
app = create_agent_graph(enable_debug=False)
