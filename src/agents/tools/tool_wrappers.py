"""
Campaign creation tool wrapper with consistent interface
"""

from typing import Dict, Any, Optional
import logging
import time
from src.api.meta_ads_api import MetaAdsAPI
from src.agents.tools.base_tool import BaseTool, ToolResult


class CampaignCreationToolWrapper(BaseTool):
    """Wrapper for campaign creation tools with consistent interface"""

    def __init__(self, meta_api: MetaAdsAPI):
        super().__init__("CampaignCreationTool")
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)

    def run(self, operation: str, **kwargs) -> ToolResult:
        """Execute various campaign creation operations"""
        try:
            if operation == "create_campaign":
                return self.create_campaign(
                    name=kwargs.get('name'),
                    objective=kwargs.get('objective'),
                    status=kwargs.get('status', 'PAUSED')
                )
            elif operation == "create_ad_set":
                return self.create_ad_set(
                    campaign_id=kwargs.get('campaign_id'),
                    name=kwargs.get('name'),
                    daily_budget=kwargs.get('daily_budget'),
                    targeting=kwargs.get('targeting', {}),
                    status=kwargs.get('status', 'PAUSED')
                )
            elif operation == "create_ad":
                return self.create_ad(
                    ad_set_id=kwargs.get('ad_set_id'),
                    name=kwargs.get('name'),
                    creative_data=kwargs.get('creative_data'),
                    status=kwargs.get('status', 'PAUSED')
                )
            elif operation == "update_campaign":
                return self.update_campaign(
                    campaign_id=kwargs.get('campaign_id'),
                    name=kwargs.get('name'),
                    status=kwargs.get('status')
                )
            elif operation == "delete_campaign":
                return self.delete_campaign(campaign_id=kwargs.get('campaign_id'))
            else:
                return ToolResult(
                    success=False,
                    error=f"Operation '{operation}' not supported",
                    metadata={'operation': operation}
                )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': operation, 'kwargs': kwargs}
            )

    def create_campaign(self, name: str, objective: str, status: str = "PAUSED") -> ToolResult:
        """Cria uma nova campanha"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos um ID simulado
            campaign_id = f"camp_{int(time.time())}"
            self.logger.info(f"Created campaign {campaign_id} with name '{name}'")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data={"campaign_id": campaign_id},
                metadata={
                    'operation': 'create_campaign',
                    'name': name,
                    'objective': objective,
                    'status': status,
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error creating campaign: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={
                    'operation': 'create_campaign',
                    'name': name,
                    'objective': objective,
                    'status': status
                }
            )

    def update_campaign(self, campaign_id: str, name: Optional[str] = None,
                       status: Optional[str] = None) -> ToolResult:
        """Atualiza uma campanha existente"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            self.logger.info(f"Updated campaign {campaign_id}")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data={"campaign_id": campaign_id},
                metadata={
                    'operation': 'update_campaign',
                    'campaign_id': campaign_id,
                    'name': name,
                    'status': status,
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error updating campaign {campaign_id}: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={
                    'operation': 'update_campaign',
                    'campaign_id': campaign_id,
                    'name': name,
                    'status': status
                }
            )

    def delete_campaign(self, campaign_id: str) -> ToolResult:
        """Exclui uma campanha"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            self.logger.info(f"Deleted campaign {campaign_id}")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data={"campaign_id": campaign_id},
                metadata={
                    'operation': 'delete_campaign',
                    'campaign_id': campaign_id,
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error deleting campaign {campaign_id}: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={
                    'operation': 'delete_campaign',
                    'campaign_id': campaign_id
                }
            )

    def create_ad_set(self, campaign_id: str, name: str, daily_budget: int,
                     targeting: Dict[str, Any], status: str = "PAUSED") -> ToolResult:
        """Cria um conjunto de anúncios em uma campanha"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos um ID simulado
            ad_set_id = f"adset_{int(time.time())}"
            self.logger.info(f"Created ad set {ad_set_id} in campaign {campaign_id}")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data={"ad_set_id": ad_set_id},
                metadata={
                    'operation': 'create_ad_set',
                    'campaign_id': campaign_id,
                    'name': name,
                    'daily_budget': daily_budget,
                    'targeting': targeting,
                    'status': status,
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error creating ad set: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={
                    'operation': 'create_ad_set',
                    'campaign_id': campaign_id,
                    'name': name,
                    'daily_budget': daily_budget,
                    'targeting': targeting,
                    'status': status
                }
            )

    def create_ad(self, ad_set_id: str, name: str, creative_data: Dict[str, Any],
                 status: str = "PAUSED") -> ToolResult:
        """Cria um anúncio em um conjunto de anúncios"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos um ID simulado
            ad_id = f"ad_{int(time.time())}"
            self.logger.info(f"Created ad {ad_id} in ad set {ad_set_id}")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data={"ad_id": ad_id},
                metadata={
                    'operation': 'create_ad',
                    'ad_set_id': ad_set_id,
                    'name': name,
                    'creative_data': creative_data,
                    'status': status,
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error creating ad: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={
                    'operation': 'create_ad',
                    'ad_set_id': ad_set_id,
                    'name': name,
                    'creative_data': creative_data,
                    'status': status
                }
            )


class AudienceDataToolWrapper(BaseTool):
    """Wrapper for audience data tools with consistent interface"""

    def __init__(self, meta_api: MetaAdsAPI):
        super().__init__("AudienceDataTool")
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)

    def run(self, operation: str, **kwargs) -> ToolResult:
        """Execute various audience data operations"""
        try:
            if operation == "get_all_audiences":
                return self.get_all_audiences()
            elif operation == "get_interest_audiences":
                return self.get_interest_audiences()
            elif operation == "get_remarketing_audiences":
                return self.get_remarketing_audiences()
            elif operation == "get_lookalike_audiences":
                return self.get_lookalike_audiences()
            elif operation == "get_behavior_audiences":
                return self.get_behavior_audiences()
            else:
                return ToolResult(
                    success=False,
                    error=f"Operation '{operation}' not supported",
                    metadata={'operation': operation}
                )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': operation, 'kwargs': kwargs}
            )

    def get_interest_audiences(self) -> ToolResult:
        """Obtém públicos baseados em interesses"""
        start_time = time.time()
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
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data=interests,
                metadata={
                    'operation': 'get_interest_audiences',
                    'count': len(interests),
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error retrieving interest audiences: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': 'get_interest_audiences'}
            )

    def get_remarketing_audiences(self) -> ToolResult:
        """Obtém públicos de remarketing"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            remarketing = [
                {"id": "remarketing_1", "name": "Visitantes do Site", "size": 50000},
                {"id": "remarketing_2", "name": "Abandonaram Carrinho", "size": 15000},
                {"id": "remarketing_3", "name": "Compradores Recentes", "size": 8000}
            ]
            self.logger.info(f"Retrieved {len(remarketing)} remarketing audiences")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data=remarketing,
                metadata={
                    'operation': 'get_remarketing_audiences',
                    'count': len(remarketing),
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error retrieving remarketing audiences: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': 'get_remarketing_audiences'}
            )

    def get_lookalike_audiences(self) -> ToolResult:
        """Obtém públicos lookalike"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            lookalike = [
                {"id": "lookalike_1", "name": "Lookalike 1% Compradores", "size": 200000},
                {"id": "lookalike_2", "name": "Lookalike 5% Visitantes", "size": 1000000}
            ]
            self.logger.info(f"Retrieved {len(lookalike)} lookalike audiences")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data=lookalike,
                metadata={
                    'operation': 'get_lookalike_audiences',
                    'count': len(lookalike),
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error retrieving lookalike audiences: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': 'get_lookalike_audiences'}
            )

    def get_behavior_audiences(self) -> ToolResult:
        """Obtém públicos baseados em comportamento"""
        start_time = time.time()
        try:
            # Na implementação real, você faria chamadas à API do Meta Ads aqui
            # Por enquanto, retornamos dados simulados
            behavior = [
                {"id": "behavior_1", "name": "Usuários Mobile", "size": 3000000},
                {"id": "behavior_2", "name": "Compradores Frequentes", "size": 200000}
            ]
            self.logger.info(f"Retrieved {len(behavior)} behavior audiences")
            
            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data=behavior,
                metadata={
                    'operation': 'get_behavior_audiences',
                    'count': len(behavior),
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error retrieving behavior audiences: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': 'get_behavior_audiences'}
            )

    def get_all_audiences(self) -> ToolResult:
        """Obtém todos os tipos de públicos"""
        start_time = time.time()
        try:
            # Obter todos os tipos de audiências
            interests_result = self.get_interest_audiences()
            remarketing_result = self.get_remarketing_audiences()
            lookalike_result = self.get_lookalike_audiences()
            behavior_result = self.get_behavior_audiences()

            all_audiences = {
                "interests": interests_result.data if interests_result.success else [],
                "remarketing": remarketing_result.data if remarketing_result.success else [],
                "lookalike": lookalike_result.data if lookalike_result.success else [],
                "behavior": behavior_result.data if behavior_result.success else [],
            }

            self.logger.info(f"Retrieved all audiences: {sum(len(aud) for aud in all_audiences.values())} total")

            duration = time.time() - start_time
            return ToolResult(
                success=True,
                data=all_audiences,
                metadata={
                    'operation': 'get_all_audiences',
                    'total_count': sum(len(aud) for aud in all_audiences.values()),
                    'duration': duration
                }
            )
        except Exception as e:
            self.logger.error(f"Error retrieving all audiences: {e}")
            return ToolResult(
                success=False,
                error=str(e),
                metadata={'operation': 'get_all_audiences'}
            )