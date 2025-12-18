"""
Script para investigar problemas com o cálculo do CTR e o campo adtrust_dsl.
"""

import sys
import os

# Adicionar o diretório src ao path para poder importar os módulos
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from api.meta_ads_api import MetaAdsAPI
from config.settings import Settings

def investigate_ctr_and_fields():
    """Investiga o cálculo do CTR e o problema com o campo adtrust_dsl."""
    
    # Carregar configurações
    settings = Settings()
    
    # Instanciar o cliente da API
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN, settings.META_SELECTED_ACCOUNT_ID)
    
    print("🔍 Investigando problema com o campo adtrust_dsl...")
    
    # Testar com um conjunto de campos mais básico para contas de anúncios
    response = meta_api._make_request("me/adaccounts", {
        "fields": "id,name,account_status,currency,amount_spent,balance"
    })
    
    if response and 'data' in response:
        print(f"✅ Requisição com campos básicos bem-sucedida. Encontradas {len(response['data'])} contas.")
        for account in response['data'][:3]:  # Mostrar apenas as primeiras 3
            print(f"   - {account.get('name', 'N/A')} (ID: {account.get('id', 'N/A')})")
    else:
        print("❌ Falha na requisição com campos básicos.")
        if response and 'error' in response:
            print(f"   Erro: {response['error']}")
    
    print("\n🔍 Investigando cálculo do CTR...")
    
    # Buscar dados de campanhas com mais detalhes para verificar o CTR
    campaigns_summary = meta_api.get_campaigns_summary()
    
    if campaigns_summary:
        print(f"✅ Encontradas {len(campaigns_summary)} campanhas. Analisando CTR...")
        for i, campaign in enumerate(campaigns_summary[:5]):  # Analisar as primeiras 5
            print(f"\n   Campanha {i+1}:")
            print(f"     Nome: {campaign.get('campaign_name', 'N/A')}")
            print(f"     ID: {campaign.get('id', 'N/A')}")
            print(f"     Impressões: {campaign.get('impressions', 0)}")
            print(f"     Cliques: {campaign.get('clicks', 0)}")
            print(f"     CTR calculado: {campaign.get('ctr', 0):.2%}")
            
            # Verificar se o CTR parece correto
            impressions = campaign.get('impressions', 0)
            clicks = campaign.get('clicks', 0)
            if impressions > 0:
                calculated_ctr = clicks / impressions
                print(f"     CTR esperado: {calculated_ctr:.2%}")
                if abs(calculated_ctr - campaign.get('ctr', 0)) > 0.01:  # Diferença maior que 1%
                    print(f"     ⚠️  Diferença significativa no CTR!")
            else:
                print(f"     ⚠️  Sem impressões para calcular CTR")
    else:
        print("❌ Nenhuma campanha encontrada para análise.")
    
    print("\n🔍 Verificando dados brutos da API para uma campanha...")
    
    # Se houver campanhas, buscar dados brutos para a primeira
    if campaigns_summary:
        first_campaign_id = campaigns_summary[0]['id']
        print(f"   Buscando dados brutos para campanha ID: {first_campaign_id}")
        
        # Buscar dados da campanha
        campaign_response = meta_api._make_request(f"{first_campaign_id}", {
            "fields": "id,name,status,objective"
        })
        
        if campaign_response:
            print(f"   Dados da campanha: {campaign_response}")
        else:
            print("   ❌ Falha ao buscar dados da campanha")
        
        # Buscar insights da campanha
        insights_response = meta_api._make_request(f"{first_campaign_id}/insights", {
            "fields": "campaign_name,spend,impressions,clicks,reach,ctr,cpc,cpm",
            "date_preset": "last_30d",
            "limit": 1
        })
        
        if insights_response and 'data' in insights_response:
            print(f"   Dados de insights: {insights_response['data']}")
            if insights_response['data']:
                insights = insights_response['data'][0]
                print(f"   CTR da API: {insights.get('ctr', 'N/A')}")
        else:
            print("   ❌ Falha ao buscar insights da campanha")
            if insights_response and 'error' in insights_response:
                print(f"   Erro: {insights_response['error']}")

if __name__ == "__main__":
    investigate_ctr_and_fields()