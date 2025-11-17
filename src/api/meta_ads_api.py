"""
Cliente para API do Meta Ads (Facebook/Instagram)
"""

import requests
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import time

class MetaAdsAPI:
    """Cliente para interagir com a API do Meta Ads"""
    
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = "https://graph.facebook.com/v23.0"
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Optional[Dict]:
        """Faz requisição para a API"""
        if not params:
            params = {}
        
        params['access_token'] = self.access_token
        
        try:
            response = requests.get(f"{self.base_url}/{endpoint}", params=params)
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro na requisição para {endpoint}: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Testa conexão com a API"""
        try:
            response = self._make_request("me", {"fields": "id,name"})
            return response is not None and 'id' in response
        except Exception as e:
            self.logger.error(f"Erro no teste de conexão: {e}")
            return False
    
    def get_ad_accounts(self) -> List[Dict[str, Any]]:
        """Busca contas de anúncios"""
        response = self._make_request("me/adaccounts", {
            "fields": "id,name,account_status,currency,timezone_name"
        })
        
        if response and 'data' in response:
            return response['data']
        return []
    
    def get_campaigns_summary(self) -> List[Dict[str, Any]]:
        """Busca resumo das campanhas (dados simulados para demo)"""
        # Em produção, fazer requisição real para API
        # Por enquanto, retornamos dados simulados
        
        np.random.seed(42)  # Para resultados consistentes
        
        campaigns = []
        campaign_names = [
            "Campanha Verão 2024", "Black Friday Especial", "Lançamento Produto X",
            "Remarketing Carrinho", "Lookalike Compradores", "Interesse Fitness",
            "Geolocalização SP", "Vídeo Engajamento", "Conversão Mobile",
            "Brand Awareness", "Lead Generation", "App Install Campaign"
        ]
        
        for i, name in enumerate(campaign_names):
            campaign = {
                'id': f'campaign_{i+1}',
                'campaign_name': name,
                'status': np.random.choice(['ACTIVE', 'PAUSED'], p=[0.8, 0.2]),
                'objective': np.random.choice(['CONVERSIONS', 'TRAFFIC', 'REACH', 'BRAND_AWARENESS']),
                'spend': np.random.uniform(100, 5000),
                'impressions': np.random.randint(1000, 100000),
                'clicks': np.random.randint(50, 5000),
                'reach': np.random.randint(800, 80000),
                'created_time': datetime.now() - timedelta(days=np.random.randint(1, 90))
            }
            
            # Calcular métricas derivadas
            campaign['ctr'] = campaign['clicks'] / campaign['impressions'] if campaign['impressions'] > 0 else 0
            campaign['cpc'] = campaign['spend'] / campaign['clicks'] if campaign['clicks'] > 0 else 0
            campaign['cpm'] = (campaign['spend'] / campaign['impressions']) * 1000 if campaign['impressions'] > 0 else 0
            
            campaigns.append(campaign)
        
        return campaigns
    
    def get_campaigns(self, date_range=None, status="Todas", objective="Todos") -> List[Dict[str, Any]]:
        """Busca campanhas com filtros"""
        campaigns = self.get_campaigns_summary()
        
        # Aplicar filtros
        if status != "Todas":
            status_map = {
                "Ativas": "ACTIVE",
                "Pausadas": "PAUSED",
                "Finalizadas": "ARCHIVED"
            }
            campaigns = [c for c in campaigns if c['status'] == status_map.get(status, status)]
        
        if objective != "Todos":
            campaigns = [c for c in campaigns if c['objective'] == objective]
        
        return campaigns
    
    def get_campaigns_list(self) -> List[Dict[str, str]]:
        """Retorna lista simples de campanhas para seleção"""
        campaigns = self.get_campaigns_summary()
        return [{'id': c['id'], 'name': c['campaign_name']} for c in campaigns]
    
    def get_campaign_time_series(self, campaign_id: str) -> List[Dict[str, Any]]:
        """Busca dados temporais de uma campanha (simulado)"""
        np.random.seed(hash(campaign_id) % 2**32)  # Seed baseado no ID para consistência
        
        # Gerar 30 dias de dados
        dates = [datetime.now() - timedelta(days=i) for i in range(30, 0, -1)]
        
        time_series = []
        for date in dates:
            daily_data = {
                'date': date.strftime('%Y-%m-%d'),
                'spend': np.random.uniform(50, 300),
                'impressions': np.random.randint(500, 5000),
                'clicks': np.random.randint(20, 200),
                'reach': np.random.randint(400, 4000)
            }
            
            # Calcular métricas
            daily_data['ctr'] = daily_data['clicks'] / daily_data['impressions']
            daily_data['cpc'] = daily_data['spend'] / daily_data['clicks']
            daily_data['cpm'] = (daily_data['spend'] / daily_data['impressions']) * 1000
            
            time_series.append(daily_data)
        
        return time_series
    
    def get_audience_insights(self, campaign_id: str) -> Dict[str, Any]:
        """Busca insights de audiência (simulado)"""
        np.random.seed(hash(campaign_id) % 2**32)
        
        # Distribuição por idade
        age_ranges = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+']
        age_distribution = {}
        
        for age_range in age_ranges:
            age_distribution[age_range] = np.random.randint(10, 100)
        
        # Distribuição por gênero
        gender_distribution = {
            'Masculino': np.random.randint(40, 60),
            'Feminino': np.random.randint(40, 60),
            'Não especificado': np.random.randint(1, 5)
        }
        
        return {
            'age_distribution': age_distribution,
            'gender_distribution': gender_distribution
        }
    
    def get_campaign_details(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        """Busca detalhes específicos de uma campanha"""
        campaigns = self.get_campaigns_summary()
        
        for campaign in campaigns:
            if campaign['id'] == campaign_id:
                return campaign
        
        return None
