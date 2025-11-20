"""
Aplicação LangGraph para visualização no LangGraph Studio
"""

from src.agents.graphs.agency_graph import create_agent_graph
from src.api.meta_ads_api import MetaAdsAPI
from src.config.settings import Settings
from src.agents.tools import initialize_all_tools

# Criar instância da API do Meta Ads
settings = Settings()
meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN, settings.META_SELECTED_ACCOUNT_ID)

# Inicializar todas as ferramentas
initialize_all_tools(meta_api)

# Criar e exportar o grafo de agentes
graph = create_agent_graph()

# Para uso com LangGraph Studio
if __name__ == "__main__":
    # Isso permite que o LangGraph Studio carregue o grafo
    graph