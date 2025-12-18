"""
Definição do grafo de agentes usando LangGraph para agência de marketing
"""

from langgraph.graph import StateGraph, START, END
from src.agents.states.state import AgentState
from src.agents.nodes.message_classifier_agent import MessageClassifierAgent
from src.agents.nodes.customer_service_agent import CustomerServiceAgent
from src.agents.nodes.insights_agent import InsightsAgent
from src.agents.nodes.planner_agent import PlannerAgent
from src.agents.nodes.executor_agent import ExecutorAgent
from src.agents.nodes.social_media_agent import SocialMediaAgent


def create_agent_graph(db_manager=None):
    """
    Cria o grafo de agentes para atendimento de agência de marketing,
    seguindo o fluxo: Classificador -> Briefing -> Planner -> Executor.
    """

    # Instanciar agentes
    message_classifier_agent = MessageClassifierAgent()
    # O CustomerServiceAgent agora atua como coletor de briefing
    customer_service_agent = CustomerServiceAgent()
    planner_agent = PlannerAgent(db_manager=db_manager)
    executor_agent = ExecutorAgent(db_manager=db_manager)
    social_media_agent = SocialMediaAgent()
    # O InsightsAgent pode ser usado para suporte ou análises diretas
    insights_agent = InsightsAgent()

    # Criar grafo
    workflow = StateGraph(AgentState)

    # Adicionar nós
    workflow.add_node("message_classifier", message_classifier_agent.run)
    workflow.add_node("customer_service", customer_service_agent.run)
    workflow.add_node("planner", planner_agent.run)
    workflow.add_node("executor", executor_agent.run)
    workflow.add_node("social_media", social_media_agent.run)
    workflow.add_node("insights", insights_agent.run)

    # Definir ponto de partida
    workflow.add_edge(START, "message_classifier")

    # 1. Classificador decide o próximo passo
    workflow.add_conditional_edges(
        "message_classifier",
        lambda state: state.get("next_agent"),
        {
            "customer_service": "customer_service",  # Inicia fluxo de campanha
            "social_media": "social_media",
            "insights": "insights",  # Para perguntas de suporte/análise
            "__end__": END
        }
    )

    # 2. Fluxo de Campanha
    # Customer Service (Briefing) -> Planner
    workflow.add_edge("customer_service", "planner")

    # Planner -> Aguarda aprovação. Se aprovado -> Executor, Se rejeitado -> Customer Service
    workflow.add_conditional_edges(
        "planner",
        lambda state: "executor" if state.get("plan_approved") else "customer_service",
        {
            "executor": "executor",
            "customer_service": "customer_service"
        }
    )

    # Executor -> Se sucesso -> FIM, Se erro -> Planner
    workflow.add_conditional_edges(
        "executor",
        lambda state: "__end__" if state.get("execution_success") else "planner",
        {
            "planner": "planner",
            "__end__": END
        }
    )

    # 3. Fluxo de Social Media (mantido como antes)
    workflow.add_conditional_edges(
        "social_media",
        lambda state: "insights" if state.get("request_analysis") else "__end__",
        {
            "insights": "insights",
            "__end__": END
        }
    )

    # 4. Fluxo de Insights/Suporte (termina após a resposta)
    workflow.add_edge("insights", END)

    return workflow.compile()