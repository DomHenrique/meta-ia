"""
Main tools initialization for the marketing agency agents
"""

from typing import Optional
from src.api.meta_ads_api import MetaAdsAPI
from src.agents.tools.campaign_tools import initialize_tools as initialize_campaign_tools
from src.agents.tools.audience_tools import initialize_audience_tools
from src.agents.tools.ad_tools import initialize_ad_tools
from src.agents.tools.campaign_creation_tools import initialize_campaign_creation_tools
from src.agents.tools.campaign_listing_tools import initialize_campaign_listing_tools
from src.agents.tools.social_media_tools import initialize_social_media_tool


def initialize_all_tools(meta_api: MetaAdsAPI):
    """Inicializa todas as ferramentas globais"""
    # Inicializar ferramentas de campanha
    initialize_campaign_tools(meta_api)
    
    # Inicializar ferramentas de audiência
    initialize_audience_tools(meta_api)
    
    # Inicializar ferramentas de anúncios e conjuntos de anúncios
    initialize_ad_tools(meta_api)
    
    # Inicializar ferramentas de criação de campanhas
    initialize_campaign_creation_tools(meta_api)
    
    # Inicializar ferramentas de listagem de campanhas
    initialize_campaign_listing_tools(meta_api)
    
    # Inicializar ferramenta de mídias sociais
    initialize_social_media_tool(meta_api)