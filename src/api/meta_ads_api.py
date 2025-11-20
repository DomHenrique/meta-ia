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
import json

class MetaAdsAPI:
    """Cliente para interagir com a API do Meta Ads"""
    
    def __init__(self, access_token: str, selected_account_id: Optional[str] = None):
        self.access_token = access_token
        self.selected_account_id = selected_account_id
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
        
        # Adicionar access token
        params['access_token'] = self.access_token
        
        # Converter parâmetros complexos (como time_range) para JSON string
        processed_params = {}
        for key, value in params.items():
            if isinstance(value, dict):
                # Parâmetros como time_range devem ser passados como JSON string
                processed_params[key] = json.dumps(value)
            else:
                processed_params[key] = value
        
        try:
            response = requests.get(f"{self.base_url}/{endpoint}", params=processed_params)
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.HTTPError as e:
            error_msg = f"Erro HTTP na requisição para {endpoint}: {e}"
            if hasattr(e.response, 'text'):
                error_msg += f" - Resposta: {e.response.text}"
            self.logger.error(error_msg)
            return None
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro na requisição para {endpoint}: {e}")
            return None
        except json.JSONDecodeError as e:
            self.logger.error(f"Erro ao decodificar JSON da resposta de {endpoint}: {e}")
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
    
    def get_ad_account_id(self) -> Optional[str]:
        """Busca o ID da conta de anúncios (usa selected_account_id se configurado)"""
        # Se um account ID foi especificado, usar diretamente
        if self.selected_account_id:
            account_id = self.selected_account_id.replace('act_', '') if self.selected_account_id.startswith('act_') else self.selected_account_id
            return account_id
        
        # Caso contrário, buscar a primeira conta disponível
        try:
            accounts = self.get_ad_accounts()
            if accounts and len(accounts) > 0:
                # Retorna o ID da primeira conta (removendo o prefixo 'act_' se existir)
                account_id = accounts[0].get('id', '')
                return account_id.replace('act_', '') if account_id.startswith('act_') else account_id
            return None
        except Exception as e:
            self.logger.error(f"Erro ao buscar ad account ID: {e}")
            return None
    
    def get_campaigns_summary(self, ad_account_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Busca resumo das campanhas da API Meta Ads"""
        if not self.access_token:
            self.logger.warning("Access token não configurado. Retornando lista vazia.")
            return []
        
        # Buscar ad account ID se não fornecido
        if not ad_account_id:
            ad_account_id = self.get_ad_account_id()
        
        if not ad_account_id:
            self.logger.warning("Ad Account ID não encontrado. Verifique as permissões do token.")
            return []
        
        try:
            # Buscar campanhas com campos básicos
            campaigns_response = self._make_request(
                f"act_{ad_account_id}/campaigns",
                {
                    "fields": "id,name,status,objective,created_time,updated_time",
                    "limit": 100
                }
            )
            
            if not campaigns_response or 'data' not in campaigns_response:
                self.logger.warning("Nenhuma campanha encontrada ou resposta inválida da API")
                return []
            
            campaigns = campaigns_response['data']
            
            # Buscar insights para cada campanha
            campaign_ids = [camp['id'] for camp in campaigns]
            
            # Buscar insights agregados para todas as campanhas
            insights_response = self._make_request(
                f"act_{ad_account_id}/insights",
                {
                    "fields": "campaign_id,campaign_name,spend,impressions,clicks,reach,ctr,cpc,cpm",
                    "level": "campaign",
                    "time_range": {"since": (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
                                  "until": datetime.now().strftime('%Y-%m-%d')},
                    "limit": 100
                }
            )
            
            # Criar dicionário de insights por campaign_id
            insights_dict = {}
            if insights_response and 'data' in insights_response:
                for insight in insights_response['data']:
                    campaign_id = insight.get('campaign_id', '')
                    insights_dict[campaign_id] = insight
            
            # Combinar dados de campanhas com insights
            result = []
            for campaign in campaigns:
                campaign_id = campaign['id']
                insight = insights_dict.get(campaign_id, {})
                
                # Preparar dados da campanha
                campaign_data = {
                    'id': campaign_id,
                    'campaign_name': campaign.get('name', 'Sem nome'),
                    'status': campaign.get('status', 'UNKNOWN'),
                    'objective': campaign.get('objective', 'NONE'),
                    'created_time': campaign.get('created_time', ''),
                    'updated_time': campaign.get('updated_time', ''),
                    'spend': float(insight.get('spend', 0)),
                    'impressions': int(insight.get('impressions', 0)),
                    'clicks': int(insight.get('clicks', 0)),
                    'reach': int(insight.get('reach', 0)),
                    'ctr': float(insight.get('ctr', 0)) if insight.get('ctr') else 0,
                    'cpc': float(insight.get('cpc', 0)) if insight.get('cpc') else 0,
                    'cpm': float(insight.get('cpm', 0)) if insight.get('cpm') else 0
                }
                
                result.append(campaign_data)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar campanhas da API: {e}")
            return []
    
    def get_campaigns(self, date_range=None, status="Todas", objective="Todos", ad_account_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Busca campanhas com filtros"""
        campaigns = self.get_campaigns_summary(ad_account_id=ad_account_id)
        
        if not campaigns:
            return []
        
        # Aplicar filtros
        if status != "Todas":
            status_map = {
                "Ativas": "ACTIVE",
                "Pausadas": "PAUSED",
                "Finalizadas": "ARCHIVED"
            }
            campaigns = [c for c in campaigns if c.get('status') == status_map.get(status, status)]
        
        if objective != "Todos":
            campaigns = [c for c in campaigns if c.get('objective') == objective]
        
        # Filtrar por data se fornecido
        if date_range and isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
            if isinstance(start_date, datetime) and isinstance(end_date, datetime):
                filtered_campaigns = []
                for campaign in campaigns:
                    created_time = campaign.get('created_time', '')
                    if created_time:
                        try:
                            campaign_date = datetime.strptime(created_time.split('T')[0], '%Y-%m-%d')
                            if start_date.date() <= campaign_date.date() <= end_date.date():
                                filtered_campaigns.append(campaign)
                        except (ValueError, AttributeError):
                            # Se não conseguir parsear a data, incluir a campanha
                            filtered_campaigns.append(campaign)
                    else:
                        filtered_campaigns.append(campaign)
                campaigns = filtered_campaigns
        
        return campaigns
    
    def get_campaigns_list(self) -> List[Dict[str, str]]:
        """Retorna lista simples de campanhas para seleção"""
        campaigns = self.get_campaigns_summary()
        return [{'id': c['id'], 'name': c['campaign_name']} for c in campaigns]
    
    def get_campaign_time_series(self, campaign_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Busca dados temporais de uma campanha da API Meta Ads"""
        if not self.access_token:
            self.logger.warning("Access token não configurado.")
            return []
        
        try:
            # Calcular range de datas
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Buscar insights diários da campanha
            insights_response = self._make_request(
                f"{campaign_id}/insights",
                {
                    "fields": "date_start,spend,impressions,clicks,reach,ctr,cpc,cpm",
                    "time_range": {
                        "since": start_date.strftime('%Y-%m-%d'),
                        "until": end_date.strftime('%Y-%m-%d')
                    },
                    "time_increment": 1,  # Dados diários
                    "level": "campaign"
                }
            )
            
            if not insights_response or 'data' not in insights_response:
                self.logger.warning(f"Nenhum dado temporal encontrado para campanha {campaign_id}")
                return []
            
            time_series = []
            for insight in insights_response['data']:
                daily_data = {
                    'date': insight.get('date_start', ''),
                    'spend': float(insight.get('spend', 0)),
                    'impressions': int(insight.get('impressions', 0)),
                    'clicks': int(insight.get('clicks', 0)),
                    'reach': int(insight.get('reach', 0)),
                    'ctr': float(insight.get('ctr', 0)) if insight.get('ctr') else 0,
                    'cpc': float(insight.get('cpc', 0)) if insight.get('cpc') else 0,
                    'cpm': float(insight.get('cpm', 0)) if insight.get('cpm') else 0
                }
                time_series.append(daily_data)
            
            # Ordenar por data
            time_series.sort(key=lambda x: x['date'])
            
            return time_series
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar dados temporais da campanha {campaign_id}: {e}")
            return []
    
    def get_audience_insights(self, campaign_id: str) -> Dict[str, Any]:
        """Busca insights de audiência da API Meta Ads"""
        if not self.access_token:
            self.logger.warning("Access token não configurado.")
            return {}
        
        try:
            # Buscar dados demográficos da campanha
            insights_response = self._make_request(
                f"{campaign_id}/insights",
                {
                    "fields": "age,gender,impressions",
                    "breakdowns": "age,gender",
                    "time_range": {
                        "since": (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
                        "until": datetime.now().strftime('%Y-%m-%d')
                    },
                    "level": "campaign"
                }
            )
            
            if not insights_response or 'data' not in insights_response:
                self.logger.warning(f"Nenhum dado de audiência encontrado para campanha {campaign_id}")
                return {}
            
            # Processar dados de idade e gênero
            age_distribution = {}
            gender_distribution = {}
            
            for insight in insights_response['data']:
                age = insight.get('age', 'unknown')
                gender = insight.get('gender', 'unknown')
                impressions = int(insight.get('impressions', 0))
                
                # Agrupar por idade
                if age != 'unknown':
                    age_distribution[age] = age_distribution.get(age, 0) + impressions
                
                # Agrupar por gênero
                if gender != 'unknown':
                    # Traduzir gênero
                    gender_pt = {
                        'male': 'Masculino',
                        'female': 'Feminino',
                        'unknown': 'Não especificado'
                    }.get(gender.lower(), gender)
                    
                    gender_distribution[gender_pt] = gender_distribution.get(gender_pt, 0) + impressions
            
            return {
                'age_distribution': age_distribution,
                'gender_distribution': gender_distribution
            }
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar insights de audiência da campanha {campaign_id}: {e}")
            return {}
    
    def get_campaign_details(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        """Busca detalhes específicos de uma campanha"""
        campaigns = self.get_campaigns_summary()
        
        for campaign in campaigns:
            if campaign['id'] == campaign_id:
                return campaign
        
        return None
    
    def get_insights_comparison(self, ad_account_id: Optional[str] = None, days_current: int = 30, days_previous: int = 30) -> Dict[str, Any]:
        """Busca insights comparativos entre período atual e anterior"""
        if not self.access_token:
            self.logger.warning("Access token não configurado.")
            return {}
        
        if not ad_account_id:
            ad_account_id = self.get_ad_account_id()
        
        if not ad_account_id:
            return {}
        
        try:
            # Período atual
            end_date = datetime.now()
            start_date_current = end_date - timedelta(days=days_current)
            
            # Período anterior
            start_date_previous = start_date_current - timedelta(days=days_previous)
            end_date_previous = start_date_current
            
            # Buscar insights do período atual
            current_insights = self._make_request(
                f"act_{ad_account_id}/insights",
                {
                    "fields": "spend,impressions,clicks,reach,ctr,cpc",
                    "level": "account",
                    "time_range": {
                        "since": start_date_current.strftime('%Y-%m-%d'),
                        "until": end_date.strftime('%Y-%m-%d')
                    }
                }
            )
            
            # Buscar insights do período anterior
            previous_insights = self._make_request(
                f"act_{ad_account_id}/insights",
                {
                    "fields": "spend,impressions,clicks,reach,ctr,cpc",
                    "level": "account",
                    "time_range": {
                        "since": start_date_previous.strftime('%Y-%m-%d'),
                        "until": end_date_previous.strftime('%Y-%m-%d')
                    }
                }
            )
            
            # Processar dados
            current_data = {}
            previous_data = {}
            
            if current_insights and 'data' in current_insights and len(current_insights['data']) > 0:
                current = current_insights['data'][0]
                current_data = {
                    'spend': float(current.get('spend', 0)),
                    'impressions': int(current.get('impressions', 0)),
                    'clicks': int(current.get('clicks', 0)),
                    'reach': int(current.get('reach', 0)),
                    'ctr': float(current.get('ctr', 0)) if current.get('ctr') else 0,
                    'cpc': float(current.get('cpc', 0)) if current.get('cpc') else 0
                }
            
            if previous_insights and 'data' in previous_insights and len(previous_insights['data']) > 0:
                previous = previous_insights['data'][0]
                previous_data = {
                    'spend': float(previous.get('spend', 0)),
                    'impressions': int(previous.get('impressions', 0)),
                    'clicks': int(previous.get('clicks', 0)),
                    'reach': int(previous.get('reach', 0)),
                    'ctr': float(previous.get('ctr', 0)) if previous.get('ctr') else 0,
                    'cpc': float(previous.get('cpc', 0)) if previous.get('cpc') else 0
                }
            
            # Calcular variações percentuais
            variations = {}
            for key in ['spend', 'impressions', 'clicks', 'reach', 'ctr', 'cpc']:
                current_val = current_data.get(key, 0)
                previous_val = previous_data.get(key, 0)
                
                if previous_val > 0:
                    variation = ((current_val - previous_val) / previous_val) * 100
                    variations[key] = variation
                elif current_val > 0:
                    variations[key] = 100  # Novo dado
                else:
                    variations[key] = 0
            
            return {
                'current': current_data,
                'previous': previous_data,
                'variations': variations
            }
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar insights comparativos: {e}")
            return {}
    
    def get_campaigns_count_comparison(self, ad_account_id: Optional[str] = None) -> Dict[str, int]:
        """Compara quantidade de campanhas entre períodos"""
        if not ad_account_id:
            ad_account_id = self.get_ad_account_id()
        
        if not ad_account_id:
            return {'current': 0, 'previous': 0, 'variation': 0}
        
        try:
            # Buscar todas as campanhas com data de criação
            all_campaigns = self._make_request(
                f"act_{ad_account_id}/campaigns",
                {
                    "fields": "id,created_time",
                    "limit": 1000
                }
            )
            
            if not all_campaigns or 'data' not in all_campaigns:
                current_campaigns = self.get_campaigns_summary(ad_account_id=ad_account_id)
                current_count = len(current_campaigns)
                return {'current': current_count, 'previous': 0, 'variation': 0}
            
            # Filtrar campanhas por período
            end_date = datetime.now()
            start_date_current = end_date - timedelta(days=30)
            start_date_previous = start_date_current - timedelta(days=30)
            
            current_period_count = 0
            previous_period_count = 0
            
            for campaign in all_campaigns['data']:
                created_time_str = campaign.get('created_time', '')
                if created_time_str:
                    try:
                        # Parse da data (formato ISO: 2024-01-15T10:00:00+0000)
                        created_time = datetime.strptime(created_time_str.split('+')[0].split('.')[0], '%Y-%m-%dT%H:%M:%S')
                        
                        if created_time >= start_date_current:
                            current_period_count += 1
                        elif start_date_previous <= created_time < start_date_current:
                            previous_period_count += 1
                    except (ValueError, AttributeError):
                        # Se não conseguir parsear, ignorar
                        continue
            
            variation = current_period_count - previous_period_count
            
            return {
                'current': current_period_count,
                'previous': previous_period_count,
                'variation': variation
            }
            
        except Exception as e:
            self.logger.error(f"Erro ao comparar quantidade de campanhas: {e}")
            # Fallback: retornar contagem atual
            try:
                current_campaigns = self.get_campaigns_summary(ad_account_id=ad_account_id)
                current_count = len(current_campaigns)
                return {'current': current_count, 'previous': 0, 'variation': 0}
            except:
                return {'current': 0, 'previous': 0, 'variation': 0}
