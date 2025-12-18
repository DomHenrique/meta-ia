"""
Audience tools for the marketing agency agents
"""

from typing import Dict, Any, List, Optional
import logging
from src.api.meta_ads_api import MetaAdsAPI


class AudienceDataTool:
    """Ferramenta para buscar dados de audiências"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def get_interest_audiences(self) -> List[Dict[str, Any]]:
        """Obtém públicos baseados em interesses"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            interests = [
                {"id": "6003313228183", "name": "Tecnologia", "size": 1000000},
                {"id": "6003314218551", "name": "Viagens", "size": 800000},
                {"id": "6003313740551", "name": "Fitness", "size": 1200000},
                {"id": "6003313218551", "name": "Gastronomia", "size": 900000},
                {"id": "6003313240551", "name": "Moda", "size": 1100000}
            ]
            self.logger.info(f"Retrieved {len(interests)} interest audiences")
            return interests
        except Exception as e:
            self.logger.error(f"Error retrieving interest audiences: {e}")
            return []
    
    def get_remarketing_audiences(self) -> List[Dict[str, Any]]:
        """Obtém públicos de remarketing"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            remarketing = [
                {"id": "remarketing_1", "name": "Visitantes do Site", "size": 50000},
                {"id": "remarketing_2", "name": "Abandonaram Carrinho", "size": 15000},
                {"id": "remarketing_3", "name": "Compradores Recentes", "size": 8000}
            ]
            self.logger.info(f"Retrieved {len(remarketing)} remarketing audiences")
            return remarketing
        except Exception as e:
            self.logger.error(f"Error retrieving remarketing audiences: {e}")
            return []
    
    def get_lookalike_audiences(self) -> List[Dict[str, Any]]:
        """Obtém públicos lookalike"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            lookalike = [
                {"id": "lookalike_1", "name": "Lookalike 1% Compradores", "size": 200000},
                {"id": "lookalike_2", "name": "Lookalike 5% Visitantes", "size": 1000000}
            ]
            self.logger.info(f"Retrieved {len(lookalike)} lookalike audiences")
            return lookalike
        except Exception as e:
            self.logger.error(f"Error retrieving lookalike audiences: {e}")
            return []
    
    def get_behavior_audiences(self) -> List[Dict[str, Any]]:
        """Obtém públicos baseados em comportamento"""
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            behavior = [
                {"id": "behavior_1", "name": "Usuários Mobile", "size": 3000000},
                {"id": "behavior_2", "name": "Compradores Frequentes", "size": 200000}
            ]
            self.logger.info(f"Retrieved {len(behavior)} behavior audiences")
            return behavior
        except Exception as e:
            self.logger.error(f"Error retrieving behavior audiences: {e}")
            return []

    def get_all_audiences(self) -> Dict[str, List[Dict[str, Any]]]:
        """Agrega todas as audiências disponíveis em um único dicionário."""
        return {
            "interests": self.get_interest_audiences(),
            "remarketing": self.get_remarketing_audiences(),
            "lookalike": self.get_lookalike_audiences(),
            "behaviors": self.get_behavior_audiences(),
        }



# Instância global da ferramenta
audience_data_tool: Optional[AudienceDataTool] = None


def initialize_audience_tools(meta_api: MetaAdsAPI):
    """Inicializa a ferramenta global de audiências"""
    global audience_data_tool
    audience_data_tool = AudienceDataTool(meta_api)