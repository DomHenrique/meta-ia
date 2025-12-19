"""
Tools initialization module with consistent interfaces
"""

from typing import Dict, Any, Optional
from src.api.meta_ads_api import MetaAdsAPI
from src.agents.tools.tool_wrappers import CampaignCreationToolWrapper, AudienceDataToolWrapper


def initialize_tool_wrappers(meta_api: MetaAdsAPI) -> Dict[str, Any]:
    """
    Initialize and return tool wrappers with consistent interfaces
    """
    tools = {}

    # Initialize campaign creation tool wrapper
    tools['campaign_creation'] = CampaignCreationToolWrapper(meta_api)
    
    # Initialize audience data tool wrapper
    tools['audience_data'] = AudienceDataToolWrapper(meta_api)

    return tools