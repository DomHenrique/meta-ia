"""
Ferramentas disponíveis para os agentes
"""

from typing import Dict, Any, List, Optional
import logging
from src.api.meta_ads_api import MetaAdsAPI


class CampaignDataTool:
    """Ferramenta para buscar dados de campanhas"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def get_campaigns_summary(self) -> List[Dict[str, Any]]:
        """Obtém resumo das campanhas"""
        try:
            campaigns = self.meta_api.get_campaigns_summary()
            self.logger.info(f"Retrieved {len(campaigns)} campaigns")
            return campaigns
        except Exception as e:
            self.logger.error(f"Error retrieving campaigns: {e}")
            return []
    
    def get_campaign_details(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        """Obtém detalhes de uma campanha específica"""
        try:
            details = self.meta_api.get_campaign_details(campaign_id)
            self.logger.info(f"Retrieved details for campaign {campaign_id}")
            return details
        except Exception as e:
            self.logger.error(f"Error retrieving campaign details for {campaign_id}: {e}")
            return None
    
    def get_campaign_time_series(self, campaign_id: str) -> List[Dict[str, Any]]:
        """Obtém dados temporais de uma campanha"""
        try:
            time_series = self.meta_api.get_campaign_time_series(campaign_id)
            self.logger.info(f"Retrieved time series for campaign {campaign_id}")
            return time_series
        except Exception as e:
            self.logger.error(f"Error retrieving time series for campaign {campaign_id}: {e}")
            return []


class AudienceInsightsTool:
    """Ferramenta para buscar insights de audiência"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def get_audience_insights(self, campaign_id: str) -> Dict[str, Any]:
        """Obtém insights de audiência para uma campanha"""
        try:
            insights = self.meta_api.get_audience_insights(campaign_id)
            self.logger.info(f"Retrieved audience insights for campaign {campaign_id}")
            return insights or {}
        except Exception as e:
            self.logger.error(f"Error retrieving audience insights for {campaign_id}: {e}")
            return {}


# Instância global das ferramentas
campaign_tool: Optional[CampaignDataTool] = None
audience_tool: Optional[AudienceInsightsTool] = None


def initialize_tools(meta_api: MetaAdsAPI):
    """Inicializa as ferramentas globais"""
    global campaign_tool, audience_tool
    campaign_tool = CampaignDataTool(meta_api)
    audience_tool = AudienceInsightsTool(meta_api)