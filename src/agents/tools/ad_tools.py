"""
Ferramentas para trabalhar com anúncios e conjuntos de anúncios
"""

from typing import Dict, Any, List, Optional
import logging
from src.api.meta_ads_api import MetaAdsAPI


class AdDataTool:
    """Ferramenta para buscar e modificar dados de anúncios"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def search_ads(self, search_term: str, campaign_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Busca anúncios por nome ou ID"""
        try:
            ads = self.meta_api.search_ads(search_term, campaign_id)
            self.logger.info(f"Found {len(ads)} ads matching '{search_term}'")
            return ads
        except Exception as e:
            self.logger.error(f"Error searching ads: {e}")
            return []
    
    def get_ad_details(self, ad_id: str) -> Optional[Dict[str, Any]]:
        """Obtém detalhes de um anúncio específico"""
        try:
            details = self.meta_api.get_ad_details(ad_id)
            self.logger.info(f"Retrieved details for ad {ad_id}")
            return details
        except Exception as e:
            self.logger.error(f"Error retrieving ad details for {ad_id}: {e}")
            return None
    
    def update_ad_budget(self, ad_id: str, new_budget: float) -> bool:
        """Atualiza o orçamento de um anúncio"""
        try:
            result = self.meta_api.update_ad_budget(ad_id, new_budget)
            self.logger.info(f"Updated budget for ad {ad_id} to {new_budget}")
            return result
        except Exception as e:
            self.logger.error(f"Error updating ad budget for {ad_id}: {e}")
            return False
    
    def duplicate_ad(self, ad_id: str, new_name: str) -> Optional[str]:
        """Duplica um anúncio"""
        try:
            new_ad_id = self.meta_api.duplicate_ad(ad_id, new_name)
            self.logger.info(f"Duplicated ad {ad_id} as {new_ad_id}")
            return new_ad_id
        except Exception as e:
            self.logger.error(f"Error duplicating ad {ad_id}: {e}")
            return None
    
    def delete_ad(self, ad_id: str) -> bool:
        """Exclui um anúncio"""
        try:
            result = self.meta_api.delete_ad(ad_id)
            self.logger.info(f"Deleted ad {ad_id}")
            return result
        except Exception as e:
            self.logger.error(f"Error deleting ad {ad_id}: {e}")
            return False


class AdSetDataTool:
    """Ferramenta para buscar e modificar dados de conjuntos de anúncios"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def search_ad_sets(self, search_term: str, campaign_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Busca conjuntos de anúncios por nome ou ID"""
        try:
            ad_sets = self.meta_api.search_ad_sets(search_term, campaign_id)
            self.logger.info(f"Found {len(ad_sets)} ad sets matching '{search_term}'")
            return ad_sets
        except Exception as e:
            self.logger.error(f"Error searching ad sets: {e}")
            return []
    
    def get_ad_set_details(self, ad_set_id: str) -> Optional[Dict[str, Any]]:
        """Obtém detalhes de um conjunto de anúncios específico"""
        try:
            details = self.meta_api.get_ad_set_details(ad_set_id)
            self.logger.info(f"Retrieved details for ad set {ad_set_id}")
            return details
        except Exception as e:
            self.logger.error(f"Error retrieving ad set details for {ad_set_id}: {e}")
            return None
    
    def update_ad_set_budget(self, ad_set_id: str, new_budget: float) -> bool:
        """Atualiza o orçamento de um conjunto de anúncios"""
        try:
            result = self.meta_api.update_ad_set_budget(ad_set_id, new_budget)
            self.logger.info(f"Updated budget for ad set {ad_set_id} to {new_budget}")
            return result
        except Exception as e:
            self.logger.error(f"Error updating ad set budget for {ad_set_id}: {e}")
            return False
    
    def duplicate_ad_set(self, ad_set_id: str, new_name: str) -> Optional[str]:
        """Duplica um conjunto de anúncios"""
        try:
            new_ad_set_id = self.meta_api.duplicate_ad_set(ad_set_id, new_name)
            self.logger.info(f"Duplicated ad set {ad_set_id} as {new_ad_set_id}")
            return new_ad_set_id
        except Exception as e:
            self.logger.error(f"Error duplicating ad set {ad_set_id}: {e}")
            return None
    
    def delete_ad_set(self, ad_set_id: str) -> bool:
        """Exclui um conjunto de anúncios"""
        try:
            result = self.meta_api.delete_ad_set(ad_set_id)
            self.logger.info(f"Deleted ad set {ad_set_id}")
            return result
        except Exception as e:
            self.logger.error(f"Error deleting ad set {ad_set_id}: {e}")
            return False


# Instância global das ferramentas
ad_tool: Optional[AdDataTool] = None
ad_set_tool: Optional[AdSetDataTool] = None


def initialize_ad_tools(meta_api: MetaAdsAPI):
    """Inicializa as ferramentas globais para anúncios e conjuntos de anúncios"""
    global ad_tool, ad_set_tool
    ad_tool = AdDataTool(meta_api)
    ad_set_tool = AdSetDataTool(meta_api)