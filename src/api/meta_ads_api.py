"""
Cliente para API do Meta Ads (Facebook/Instagram)
"""

import requests
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

class MetaAdsAPI:
    """Cliente para interagir com a API do Meta Ads"""
    
    def __init__(self, access_token: str, selected_account_id: str = None, avg_order_value: float = 100.0):
        self.access_token = access_token
        self.selected_account_id = selected_account_id
        self.base_url = "https://graph.facebook.com/v20.0"  # Corrigido: removido espaços
        self.avg_order_value = avg_order_value
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Optional[Dict]:
        """Faz requisição para a API"""
        if not params:
            params = {}
        
        params['access_token'] = self.access_token
        
        try:
            url = f"{self.base_url}/{endpoint}"
            self.logger.info(f"Fazendo requisição para: {url}")
            self.logger.info(f"Parâmetros: {params}")
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                json_response = response.json()
                if 'error' in json_response:
                    self.logger.error(f"Erro na resposta da API: {json_response['error']}")
                    return json_response
                return json_response
            elif response.status_code in [400, 401]:
                try:
                    error_response = response.json()
                    self.logger.error(f"Erro de autenticação: {error_response.get('error', {}).get('message', 'Token inválido')}")
                except:
                    self.logger.error(f"Erro de autenticação: {response.status_code}")
                return None
            elif response.status_code == 403:
                try:
                    error_response = response.json()
                    self.logger.error(f"Erro de permissão (403): {error_response.get('error', {}).get('message', 'Acesso negado')}")
                except:
                    self.logger.error(f"Erro de permissão (403): Acesso negado para o endpoint {endpoint}")
                return None
            else:
                response.raise_for_status()
                return response.json()
        except requests.exceptions.HTTPError as e:
            self.logger.error(f"Erro HTTP na requisição para {endpoint}: {e}")
            return None
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro na requisição para {endpoint}: {e}")
            return None
        except ValueError as e:
            self.logger.error(f"Erro ao decodificar JSON da resposta: {e}")
            return None

    def test_connection(self) -> bool:
        """Testa conexão com a API"""
        response = self._make_request("me", {"fields": "id,name"})
        return response and 'id' in response and 'error' not in response

    def get_ad_accounts(self) -> List[Dict[str, Any]]:
        """Busca contas de anúncios"""
        response = self._make_request("me/adaccounts", {
            "fields": "id,name,account_status,currency,timezone_name,amount_spent,balance"
        })
        return response['data'] if response and 'data' in response else []

    def set_selected_account(self, account_id: str):
        """Define a conta de anúncios selecionada"""
        self.selected_account_id = account_id

    def get_campaigns_summary(self) -> List[Dict[str, Any]]:
        """Busca resumo das campanhas"""
        try:
            # Usar conta selecionada ou buscar todas as contas
            ad_accounts = [{'id': self.selected_account_id}] if self.selected_account_id else self.get_ad_accounts()
            if not ad_accounts:
                self.logger.warning("Nenhuma conta de anúncios encontrada")
                return []

            all_campaigns = []
            for account in ad_accounts:
                account_id = account['id']
                self.logger.info(f"Buscando campanhas para conta: {account_id}")
                
                response = self._make_request(f"{account_id}/campaigns", {
                    "fields": "id,name,status,objective,created_time,updated_time,account_id",
                    "limit": 100
                })

                if response and 'data' in response and 'error' not in response:
                    self.logger.info(f"Encontradas {len(response['data'])} campanhas")
                    for campaign in response['data']:
                        campaign_id = campaign['id']
                        self.logger.info(f"Buscando insights para campanha: {campaign_id}")
                        
                        # Obter insights para o período especificado
                        insights_response = self._make_request(f"{campaign_id}/insights", {
                            "fields": "campaign_name,spend,impressions,clicks,reach,ctr,cpc,cpm,frequency,actions,date_start,date_stop",
                            "date_preset": "last_30d",
                            "limit": 1
                        })

                        # Estrutura de dados alinhada com o dashboard
                        campaign_data = {
                            'campaign_id': campaign_id,
                            'campaign_name': campaign.get('name', 'N/A'),
                            'status': campaign.get('status', 'N/A'),
                            'objective': campaign.get('objective', 'N/A'),
                            'spend': 0,
                            'impressions': 0,
                            'clicks': 0,
                            'reach': 0,
                            'ctr': 0,
                            'cpc': 0,
                            'cpm': 0,
                            'frequency': 0,
                            'conversions': 0,
                            'cpa': 0,
                            'roas': 0,
                            'created_time': campaign.get('created_time'),
                            'updated_time': campaign.get('updated_time'),
                            'account_id': account_id,
                            'date_start': None,
                            'date_stop': None
                        }

                        if insights_response and 'data' in insights_response and insights_response['data']:
                            insights = insights_response['data'][0]
                            campaign_data['spend'] = float(insights.get('spend', 0))
                            campaign_data['impressions'] = int(insights.get('impressions', 0))
                            campaign_data['clicks'] = int(insights.get('clicks', 0))
                            campaign_data['reach'] = int(insights.get('reach', 0))
                            campaign_data['frequency'] = float(insights.get('frequency', 0))
                            
                            # Cálculo de CTR
                            ctr_value = insights.get('ctr', 0)
                            if isinstance(ctr_value, str):
                                campaign_data['ctr'] = float(ctr_value) / 100 if ctr_value else 0
                            else:
                                campaign_data['ctr'] = float(ctr_value) / 100 if ctr_value else 0
                            
                            campaign_data['cpc'] = float(insights.get('cpc', 0))
                            campaign_data['cpm'] = float(insights.get('cpm', 0))
                            
                            # Datas para gráficos
                            campaign_data['date_start'] = insights.get('date_start')
                            campaign_data['date_stop'] = insights.get('date_stop')

                            # Conversões
                            actions = insights.get('actions', [])
                            for action in actions:
                                if action.get('action_type') == 'purchase':
                                    campaign_data['conversions'] = int(action.get('value', 0))
                                    break
                            
                            # CPA e ROAS
                            if campaign_data['conversions'] > 0:
                                campaign_data['cpa'] = campaign_data['spend'] / campaign_data['conversions']
                            if campaign_data['spend'] > 0:
                                campaign_data['roas'] = (campaign_data['conversions'] * self.avg_order_value) / campaign_data['spend']

                        all_campaigns.append(campaign_data)
                        self.logger.info(f"Campanha processada: {campaign_data['campaign_name']} - Gasto: R$ {campaign_data['spend']}")
                else:
                    self.logger.error(f"Erro ao buscar campanhas para conta {account_id}: {response}")
            return all_campaigns
        except Exception as e:
            self.logger.error(f"Erro ao buscar campanhas: {e}", exc_info=True)
            return []

    def get_campaigns(self, date_range: Tuple[datetime, datetime] = None, status="Todas", objective="Todos") -> List[Dict[str, Any]]:
        """Busca campanhas com filtros"""
        return self.get_campaigns_summary()

    def get_campaigns_list(self) -> List[Dict[str, str]]:
        """Lista de campanhas para UI"""
        try:
            self.logger.info("Iniciando get_campaigns_list")
            campaigns = self.get_campaigns_summary()
            self.logger.info(f"get_campaigns_summary retornou {len(campaigns)} campanhas")
            
            result = []
            for i, campaign in enumerate(campaigns):
                self.logger.info(f"Processando campanha {i}: {campaign}")
                
                # Priorizar campaign_id, fallback para id
                campaign_id = campaign.get('campaign_id')
                if not campaign_id:
                    campaign_id = campaign.get('id')
                
                # Priorizar campaign_name, fallback para name
                campaign_name = campaign.get('campaign_name')
                if not campaign_name:
                    campaign_name = campaign.get('name', 'Sem nome')
                
                # Apenas adicionar se tiver ID válido
                if campaign_id:
                    result.append({
                        'id': str(campaign_id),
                        'name': str(campaign_name)
                    })
                    self.logger.info(f"Adicionada campanha: {campaign_id} - {campaign_name}")
                else:
                    self.logger.warning(f"Campanha sem ID válido: {campaign}")
            
            self.logger.info(f"Lista final gerada com {len(result)} itens")
            return result
        except Exception as e:
            self.logger.error(f"Erro ao obter lista de campanhas: {e}", exc_info=True)
            return []

    def get_campaign_time_series(self, campaign_id: str, breakdowns: Dict[str, str] = None) -> List[Dict[str, Any]]:
        """Série temporal com suporte a breakdowns (para filtros)"""
        try:
            self.logger.info(f"Iniciando get_campaign_time_series para campanha {campaign_id}")
            
            params = {
                "fields": "date_start,spend,impressions,clicks,reach,ctr,cpc,cpm,actions",
                "date_preset": "last_30d",
                "time_increment": 1,
                "limit": 30
            }
            
            response = self._make_request(f"{campaign_id}/insights", params)
            if response and 'data' in response:
                self.logger.info(f"Dados temporais obtidos: {len(response['data'])} registros")
                data = []
                for d in response['data']:
                    conversions = 0
                    actions = d.get('actions', [])
                    for act in actions:
                        if act.get('action_type') == 'purchase':
                            conversions = int(act.get('value', 0))
                            break
                    data.append({
                        'date_start': d.get('date_start'),
                        'spend': float(d.get('spend', 0)),
                        'impressions': int(d.get('impressions', 0)),
                        'clicks': int(d.get('clicks', 0)),
                        'reach': int(d.get('reach', 0)),
                        'ctr': float(d.get('ctr', 0)) / 100 if d.get('ctr') else 0,
                        'cpc': float(d.get('cpc', 0)),
                        'cpm': float(d.get('cpm', 0)),
                        'conversions': conversions
                    })
                data.sort(key=lambda x: x['date_start'])
                self.logger.info(f"Retornando {len(data)} registros processados")
                return data
            self.logger.info("Nenhum dado temporal encontrado")
            return []
        except Exception as e:
            self.logger.error(f"Erro em time series: {e}", exc_info=True)
            return []

    def get_audience_insights(self, campaign_id: str) -> Dict[str, Any]:
        """Obtém insights de audiência com múltiplas segmentações"""
        try:
            self.logger.info(f"Iniciando get_audience_insights para campanha {campaign_id}")
            
            response = self._make_request(f"{campaign_id}/insights", {
                "fields": "age,gender,platform,device_platform,region,impressions",
                "breakdowns": ["age", "gender", "platform", "device_platform", "region"],
                "date_preset": "last_30d",
                "limit": 100
            })

            if response and 'data' in response:
                self.logger.info(f"Dados de audiência obtidos: {len(response['data'])} registros")
                data = response['data']
                age_dist = {}
                gender_dist = {}
                platform_dist = {}
                device_dist = {}
                region_dist = {}

                for item in data:
                    imp = int(item.get('impressions', 0))
                    if 'age' in item:
                        age_dist[item['age']] = age_dist.get(item['age'], 0) + imp
                    if 'gender' in item:
                        gender_dist[item['gender']] = gender_dist.get(item['gender'], 0) + imp
                    if 'platform' in item:
                        platform_dist[item['platform']] = platform_dist.get(item['platform'], 0) + imp
                    if 'device_platform' in item:
                        device_dist[item['device_platform']] = device_dist.get(item['device_platform'], 0) + imp
                    if 'region' in item:
                        region_dist[item['region']] = region_dist.get(item['region'], 0) + imp

                result = {
                    'age_distribution': age_dist,
                    'gender_distribution': gender_dist,
                    'platform_distribution': platform_dist,
                    'device_distribution': device_dist,
                    'region_distribution': region_dist
                }
                self.logger.info("Dados de audiência processados com sucesso")
                return result
            self.logger.info("Nenhum dado de audiência encontrado")
            return {}
        except Exception as e:
            self.logger.error(f"Erro em audience insights: {e}", exc_info=True)
            return {}

    def get_campaign_details(self, campaign_id: str) -> Optional[Dict[str, Any]]:
        """Detalhes completos da campanha"""
        try:
            self.logger.info(f"Iniciando get_campaign_details para campanha {campaign_id}")
            
            campaign_resp = self._make_request(f"{campaign_id}", {
                "fields": "id,name,status,objective,created_time,updated_time,effective_status"
            })
            if not campaign_resp:
                self.logger.warning(f"Nenhuma resposta para campanha {campaign_id}")
                return None

            insights_resp = self._make_request(f"{campaign_id}/insights", {
                "fields": "spend,impressions,clicks,reach,frequency,actions,ctr,cpc,cpm,action_values,date_start,date_stop",
                "date_preset": "maximum",
                "limit": 1
            })

            details = campaign_resp.copy() if campaign_resp else {}
            if insights_resp and 'data' in insights_resp and insights_resp['data']:
                self.logger.info("Dados de insights obtidos com sucesso")
                insights = insights_resp['data'][0]
                details.update(insights)

                # Conversões e ROAS
                actions = insights.get('actions', [])
                conversions = 0
                for action in actions:
                    if action.get('action_type') == 'purchase':
                        conversions = int(action.get('value', 0))
                        break
                details['conversions'] = conversions
                details['roas'] = (conversions * self.avg_order_value) / float(details.get('spend', 1)) if float(details.get('spend', 1)) > 0 else 0
                
                # Campos necessários para o dashboard
                details['campaign_id'] = details.get('id')
                details['campaign_name'] = details.get('name')
                details['date_start'] = insights.get('date_start')
                details['date_stop'] = insights.get('date_stop')
                
                self.logger.info(f"Detalhes da campanha processados: {details}")
            else:
                self.logger.warning("Nenhum dado de insights encontrado")
            return details
        except Exception as e:
            self.logger.error(f"Erro em get_campaign_details: {e}", exc_info=True)
            return None