"""
Script para buscar e armazenar dados reais da API do Meta Ads no banco de dados
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Carregar variáveis de ambiente do arquivo .env
from dotenv import load_dotenv
load_dotenv()

from src.config.settings import Settings
from src.database.db_manager import DatabaseManager
from src.api.meta_ads_api import MetaAdsAPI
import logging

def sync_meta_data_to_db():
    """Sincroniza dados da API do Meta Ads com o banco de dados"""
    print("🔄 Iniciando sincronização de dados Meta Ads -> Banco de dados")
    
    # Inicializar componentes
    settings = Settings()
    db_manager = DatabaseManager(settings.DATABASE_URL)
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN)
    
    # Configurar logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Testar conexões
        print("1️⃣ Testando conexões...")
        if not db_manager.test_connection():
            print("❌ Erro na conexão com o banco de dados")
            return False
            
        if not meta_api.test_connection():
            print("❌ Erro na conexão com a API do Meta Ads")
            return False
            
        print("✅ Conexões estabelecidas com sucesso")
        
        # Conectar ao banco de dados
        if not db_manager.connect():
            print("❌ Erro ao conectar com o banco de dados")
            return False
            
        # Criar tabelas se não existirem
        print("2️⃣ Criando tabelas (se necessário)...")
        if not db_manager.create_tables():
            print("❌ Erro ao criar tabelas")
            return False
        print("✅ Tabelas verificadas/criadas")
        
        # Buscar campanhas da API
        print("3️⃣ Buscando campanhas da API...")
        campaigns = meta_api.get_campaigns_summary()
        
        if not campaigns:
            print("⚠️  Nenhuma campanha encontrada")
            return False
            
        print(f"✅ {len(campaigns)} campanhas encontradas")
        
        # Inserir/atualizar campanhas no banco
        print("4️⃣ Sincronizando campanhas com o banco...")
        campaigns_inserted = 0
        campaigns_updated = 0
        
        for campaign in campaigns:
            # Preparar dados para inserção
            campaign_data = {
                'id': campaign['id'],
                'name': campaign['campaign_name'],
                'status': campaign['status'],
                'objective': campaign['objective'],
                'created_time': campaign.get('created_time')
            }
            
            # Inserir/atualizar campanha
            if db_manager.insert_campaign(campaign_data):
                campaigns_inserted += 1
            else:
                campaigns_updated += 1
                
        print(f"✅ {campaigns_inserted} campanhas inseridas, {campaigns_updated} atualizadas")
        
        # Inserir métricas das campanhas (últimos 30 dias)
        print("5️⃣ Sincronizando métricas das campanhas...")
        metrics_inserted = 0
        
        for campaign in campaigns:
            campaign_id = campaign['id']
            
            # Buscar dados temporais da campanha
            time_series_data = meta_api.get_campaign_time_series(campaign_id)
            
            for daily_data in time_series_data:
                # Preparar dados de métricas
                metrics_data = {
                    'campaign_id': campaign_id,
                    'date_start': daily_data['date'],
                    'date_stop': daily_data['date'],
                    'impressions': daily_data['impressions'],
                    'clicks': daily_data['clicks'],
                    'spend': daily_data['spend'],
                    'reach': daily_data['reach'],
                    'ctr': daily_data['ctr'],
                    'cpc': daily_data['cpc'],
                    'cpm': daily_data['cpm']
                }
                
                # Inserir métricas
                if db_manager.insert_campaign_metrics(metrics_data):
                    metrics_inserted += 1
                    
        print(f"✅ {metrics_inserted} registros de métricas inseridos")
        
        # Fechar conexão com o banco
        db_manager.disconnect()
        print("6️⃣ Sincronização concluída com sucesso!")
        
        return True
        
    except Exception as e:
        logger.error(f"Erro durante a sincronização: {e}")
        print(f"❌ Erro durante a sincronização: {e}")
        
        # Fechar conexão em caso de erro
        if db_manager.connection:
            db_manager.disconnect()
            
        return False

if __name__ == "__main__":
    sync_meta_data_to_db()