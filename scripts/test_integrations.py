"""
Script para testar todas as integrações
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.settings import Settings
from src.database.db_manager import DatabaseManager
from src.api.meta_ads_api import MetaAdsAPI
from src.chat.webhook_chat import WebhookChat
from src.auth.jwt_auth import JWTAuth

def test_all_integrations():
    """Testa todas as integrações da aplicação"""
    print("🧪 Testando integrações do Meta Ads Analyzer\n")
    
    settings = Settings()
    results = {}
    
    # Teste 1: Configurações
    print("1️⃣ Testando configurações...")
    try:
        print(f"   Database URL: {'✅ Configurado' if settings.DATABASE_URL else '❌ Não configurado'}")
        print(f"   Meta Token: {'✅ Configurado' if settings.META_ACCESS_TOKEN else '❌ Não configurado'}")
        print(f"   JWT Secret: {'✅ Configurado' if settings.JWT_SECRET_KEY else '❌ Não configurado'}")
        print(f"   Webhook URL: {'✅ Configurado' if settings.WEBHOOK_URL else '❌ Não configurado'}")
        results['config'] = True
    except Exception as e:
        print(f"   ❌ Erro nas configurações: {e}")
        results['config'] = False
    
    # Teste 2: Banco de dados
    print("\n2️⃣ Testando conexão com PostgreSQL...")
    try:
        db_manager = DatabaseManager(settings.DATABASE_URL)
        if db_manager.test_connection():
            print("   ✅ Conexão com PostgreSQL estabelecida")
            
            # Testar operações básicas
            campaigns = db_manager.get_campaigns(limit=5)
            print(f"   ✅ Campanhas encontradas: {len(campaigns)}")
            
            stats = db_manager.get_database_stats()
            print(f"   ✅ Estatísticas do banco: {stats}")
            
            results['database'] = True
        else:
            print("   ❌ Erro na conexão com PostgreSQL")
            results['database'] = False
    except Exception as e:
        print(f"   ❌ Erro no teste de banco: {e}")
        results['database'] = False
    
    # Teste 3: Meta Ads API
    print("\n3️⃣ Testando Meta Ads API...")
    try:
        if settings.META_ACCESS_TOKEN:
            meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN)
            if meta_api.test_connection():
                print("   ✅ Conexão com Meta API estabelecida")
                
                # Testar busca de campanhas
                campaigns = meta_api.get_campaigns_summary()
                print(f"   ✅ Campanhas simuladas: {len(campaigns)}")
                
                results['meta_api'] = True
            else:
                print("   ❌ Erro na conexão com Meta API")
                results['meta_api'] = False
        else:
            print("   ⚠️  Meta Access Token não configurado - usando dados simulados")
            results['meta_api'] = 'simulated'
    except Exception as e:
        print(f"   ❌ Erro no teste da Meta API: {e}")
        results['meta_api'] = False
    
    # Teste 4: Sistema de autenticação
    print("\n4️⃣ Testando sistema de autenticação...")
    try:
        jwt_auth = JWTAuth(settings.JWT_SECRET_KEY)
        
        # Testar geração de token
        token = jwt_auth.generate_token('test_user')
        print("   ✅ Geração de token JWT")
        
        # Testar verificação de token
        payload = jwt_auth.verify_token(token)
        if payload and payload.get('username') == 'test_user':
            print("   ✅ Verificação de token JWT")
            results['auth'] = True
        else:
            print("   ❌ Erro na verificação de token")
            results['auth'] = False
    except Exception as e:
        print(f"   ❌ Erro no teste de autenticação: {e}")
        results['auth'] = False
    
    # Teste 5: Webhook/Chat
    print("\n5️⃣ Testando integração webhook...")
    try:
        if settings.WEBHOOK_URL:
            webhook_chat = WebhookChat(settings.WEBHOOK_URL)
            if webhook_chat.test_webhook():
                print("   ✅ Webhook funcionando")
                results['webhook'] = True
            else:
                print("   ❌ Erro no webhook")
                results['webhook'] = False
        else:
            print("   ⚠️  Webhook URL não configurado")
            results['webhook'] = 'not_configured'
    except Exception as e:
        print(f"   ❌ Erro no teste de webhook: {e}")
        results['webhook'] = False
    
    # Resumo dos testes
    print("\n📊 Resumo dos Testes:")
    print("=" * 50)
    
    for component, status in results.items():
        if status is True:
            print(f"✅ {component.upper()}: Funcionando")
        elif status == 'simulated':
            print(f"⚠️  {component.upper()}: Simulado (configurar para produção)")
        elif status == 'not_configured':
            print(f"⚠️  {component.upper()}: Não configurado")
        else:
            print(f"❌ {component.upper()}: Com problemas")
    
    # Verificar se pode executar a aplicação
    critical_components = ['config', 'database', 'auth']
    can_run = all(results.get(comp, False) for comp in critical_components)
    
    print("\n🚀 Status da Aplicação:")
    if can_run:
        print("✅ Aplicação pronta para execução!")
        print("Execute: streamlit run app.py")
    else:
        print("❌ Aplicação não está pronta")
        print("Corrija os problemas acima antes de executar")
    
    return results

if __name__ == "__main__":
    test_integrations_results = test_all_integrations()
