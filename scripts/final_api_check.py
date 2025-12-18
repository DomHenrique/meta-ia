"""
Script para verificar o status final da conexão com a API da Meta.
"""

import sys
import os

# Adicionar o diretório src ao path para poder importar os módulos
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from api.meta_ads_api import MetaAdsAPI
from config.settings import Settings

def check_api_status():
    """Verifica o status final da conexão com a API da Meta."""
    
    # Carregar configurações
    settings = Settings()
    
    # Instanciar o cliente da API
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN, settings.META_SELECTED_ACCOUNT_ID)
    
    print("🔍 Verificando status final da conexão com a API da Meta...")
    
    # Testar conexão
    if meta_api.test_connection():
        print("✅ Conexão com a API da Meta: ESTABELECIDA")
    else:
        print("❌ Conexão com a API da Meta: FALHA")
        return
    
    # Buscar contas de anúncios
    ad_accounts = meta_api.get_ad_accounts()
    if ad_accounts:
        print(f"✅ Contas de anúncios encontradas: {len(ad_accounts)}")
    else:
        print("⚠️ Contas de anúncios encontradas: 0")
    
    # Buscar resumo das campanhas
    campaigns_summary = meta_api.get_campaigns_summary()
    if campaigns_summary:
        print(f"✅ Campanhas encontradas: {len(campaigns_summary)}")
        
        # Verificar CTR de algumas campanhas
        print("\n📊 Amostra de dados de campanhas:")
        for i, campaign in enumerate(campaigns_summary[:3]):  # Mostrar as 3 primeiras
            print(f"   {i+1}. {campaign.get('campaign_name', 'N/A')}")
            print(f"      - ID: {campaign.get('id', 'N/A')}")
            print(f"      - Status: {campaign.get('status', 'N/A')}")
            print(f"      - Objetivo: {campaign.get('objective', 'N/A')}")
            print(f"      - Gasto: R$ {campaign.get('spend', 0):.2f}")
            print(f"      - Impressões: {campaign.get('impressions', 0)}")
            print(f"      - Cliques: {campaign.get('clicks', 0)}")
            print(f"      - CTR: {campaign.get('ctr', 0):.2%}")
            print()
    else:
        print("⚠️ Campanhas encontradas: 0")
    
    print("✅ Teste concluído com sucesso!")

if __name__ == "__main__":
    check_api_status()