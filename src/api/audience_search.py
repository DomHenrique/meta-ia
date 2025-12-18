"""
Classe para busca e gerenciamento de públicos (Audiences)
"""
from typing import List, Dict, Any, Optional
from src.api.meta_ads_api import MetaAdsAPI

class AudienceSearch:
    """
    Classe responsável por buscar e filtrar públicos do Facebook Ads.
    """
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
    
    def get_all_audiences(self, ad_account_id: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Busca todos os tipos de públicos disponíveis.
        
        Args:
            ad_account_id: ID da conta de anúncios (opcional)
            
        Returns:
            Dicionário com listas de públicos por tipo (custom, saved)
        """
        custom_audiences = self.meta_api.get_custom_audiences(ad_account_id)
        saved_audiences = self.meta_api.get_saved_audiences(ad_account_id)
        
        return {
            "custom_audiences": custom_audiences,
            "saved_audiences": saved_audiences
        }
    
    def search_audiences(self, term: str, ad_account_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Busca públicos pelo nome.
        
        Args:
            term: Termo de busca
            ad_account_id: ID da conta de anúncios
            
        Returns:
            Lista de públicos que correspondem ao termo
        """
        all_data = self.get_all_audiences(ad_account_id)
        results = []
        
        term = term.lower()
        
        # Processar Custom Audiences
        for audience in all_data["custom_audiences"]:
            if term in audience.get("name", "").lower():
                audience["type"] = "Custom Audience"
                results.append(audience)
                
        # Processar Saved Audiences
        for audience in all_data["saved_audiences"]:
            if term in audience.get("name", "").lower():
                audience["type"] = "Saved Audience"
                results.append(audience)
                
        return results
