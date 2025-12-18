import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.api.meta_ads_api import MetaAdsAPI
from src.config.settings import Settings
from datetime import datetime, timedelta
import logging

# Configurar logging para ver os detalhes
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_campaigns_filtering():
    # Testa o filtro de campanhas para identificar o problema
    settings = Settings()
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN, settings.META_SELECTED_ACCOUNT_ID)
    
    # Testar conexão
    print("=== Testando conexão com a API ===")
    connection_details = meta_api.get_connection_details()
    print(f"Conexão: {connection_details}")
    
    if not connection_details.get('connected'):
        print("❌ Não foi possível conectar à API")
        return
    
    # Testar obtenção de campanhas sem filtros
    print("\n=== Obtendo campanhas sem filtros ===")
    all_campaigns = meta_api.get_campaigns_summary()
    print(f"Total de campanhas encontradas: {len(all_campaigns)}")
    
    if all_campaigns:
        print("Exemplo de campanha:")
        print(f"  Nome: {all_campaigns[0].get('campaign_name')}")
        print(f"  Status: {all_campaigns[0].get('status')}")
        print(f"  Objetivo: {all_campaigns[0].get('objective')}")
        print(f"  Data de criação: {all_campaigns[0].get('created_time')}")
        print(f"  Tipo da data: {type(all_campaigns[0].get('created_time'))}")
    
    # Testar filtro de data
    print("\n=== Testando filtro de data ===")
    # Usar um intervalo amplo para garantir que capture todas as campanhas
    date_range = (
        datetime.now() - timedelta(days=365),  # Um ano atrás
        datetime.now() + timedelta(days=1)     # Um dia no futuro
    )
    
    print(f"Intervalo de datas: {date_range[0].date()} até {date_range[1].date()}")
    
    filtered_campaigns = meta_api.get_campaigns(
        date_range=date_range,
        status="Todas",
        objective="Todos"
    )
    
    print(f"Campanhas após filtro de data: {len(filtered_campaigns)}")
    
    # Testar filtro de status
    print("\n=== Testando filtro de status ===")
    active_campaigns = meta_api.get_campaigns(
        date_range=None,
        status="Ativas",
        objective="Todos"
    )
    print(f"Campanhas ativas: {len(active_campaigns)}")
    
    # Testar filtro de objetivo
    print("\n=== Testando filtro de objetivo ===")
    conversion_campaigns = meta_api.get_campaigns(
        date_range=None,
        status="Todas",
        objective="CONVERSIONS"
    )
    print(f"Campanhas com objetivo CONVERSIONS: {len(conversion_campaigns)}")

if __name__ == "__main__":
    test_campaigns_filtering()