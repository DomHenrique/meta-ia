"""
Campaign listing tools for the marketing agency agents
"""

from typing import Dict, Any, List, Optional
import logging
from src.api.meta_ads_api import MetaAdsAPI
import json


class CampaignListingTool:
    """Ferramenta para listar e obter detalhes de campanhas, conjuntos de anúncios e anúncios"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def get_campaigns_list(self) -> List[Dict[str, Any]]:
        """Obtém lista de campanhas"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            campaigns = [
                {"id": "camp_1", "name": "Campanha de Verão", "status": "ACTIVE", "objective": "LINK_CLICKS"},
                {"id": "camp_2", "name": "Campanha de Inverno", "status": "PAUSED", "objective": "CONVERSIONS"},
                {"id": "camp_3", "name": "Campanha de Natal", "status": "ACTIVE", "objective": "REACH"}
            ]
            self.logger.info(f"Retrieved {len(campaigns)} campaigns")
            return campaigns
        except Exception as e:
            self.logger.error(f"Error retrieving campaigns list: {e}")
            return []
    
    def get_campaign_details(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        """Obtém detalhes completos de uma campanha"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            campaign_details = {
                "id": campaign_id,
                "name": "Campanha de Verão",
                "status": "ACTIVE",
                "objective": "LINK_CLICKS",
                "start_time": "2023-06-01T00:00:00Z",
                "end_time": "2023-08-31T23:59:59Z",
                "ad_sets": [
                    {
                        "id": "adset_1",
                        "name": "Conjunto de Anúncios 1",
                        "status": "ACTIVE",
                        "start_time": "2023-06-01T00:00:00Z",
                        "daily_budget": 10000
                    }
                ]
            }
            self.logger.info(f"Retrieved details for campaign {campaign_id}")
            return campaign_details
        except Exception as e:
            self.logger.error(f"Error retrieving campaign details for {campaign_id}: {e}")
            return None
    
    def get_ad_sets_list(self, campaign_id: str) -> List[Dict[str, Any]]:
        """Obtém lista de conjuntos de anúncios em uma campanha"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            ad_sets = [
                {"id": "adset_1", "name": "Conjunto de Anúncios 1", "status": "ACTIVE"},
                {"id": "adset_2", "name": "Conjunto de Anúncios 2", "status": "PAUSED"}
            ]
            self.logger.info(f"Retrieved {len(ad_sets)} ad sets for campaign {campaign_id}")
            return ad_sets
        except Exception as e:
            self.logger.error(f"Error retrieving ad sets list for campaign {campaign_id}: {e}")
            return []
    
    def get_ads_list(self, ad_set_id: str) -> List[Dict[str, Any]]:
        """Obtém lista de anúncios em um conjunto de anúncios"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            ads = [
                {"id": "ad_1", "name": "Anúncio 1", "status": "ACTIVE"},
                {"id": "ad_2", "name": "Anúncio 2", "status": "PAUSED"}
            ]
            self.logger.info(f"Retrieved {len(ads)} ads for ad set {ad_set_id}")
            return ads
        except Exception as e:
            self.logger.error(f"Error retrieving ads list for ad set {ad_set_id}: {e}")
            return []
    
    def export_campaign_details_to_json(self, campaign_id: str) -> Optional[str]:
        """Exporta detalhes de uma campanha para JSON"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos um caminho simulado
            json_path = f"/tmp/campaign_{campaign_id}_details.json"
            self.logger.info(f"Exported campaign {campaign_id} details to {json_path}")
            return json_path
        except Exception as e:
            self.logger.error(f"Error exporting campaign {campaign_id} details to JSON: {e}")
            return None


# Instância global da ferramenta
campaign_listing_tool: Optional[CampaignListingTool] = None


def initialize_campaign_listing_tools(meta_api: MetaAdsAPI):
    """Inicializa a ferramenta global de listagem de campanhas"""
    global campaign_listing_tool
    campaign_listing_tool = CampaignListingTool(meta_api)