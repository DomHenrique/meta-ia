"""
Gerenciador de banco de dados PostgreSQL
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging

class DatabaseManager:
    """Classe para gerenciar conexões e operações com PostgreSQL"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.connection = None
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """Estabelece conexão com o banco"""
        try:
            self.connection = psycopg2.connect(
                self.database_url,
                cursor_factory=RealDictCursor
            )
            self.connection.autocommit = True
            return True
        except Exception as e:
            self.logger.error(f"Erro ao conectar com banco: {e}")
            return False
    
    def disconnect(self):
        """Fecha conexão com o banco"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def test_connection(self) -> bool:
        """Testa conexão com o banco"""
        try:
            if not self.connection or self.connection.closed:
                if not self.connect():
                    return False
            
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            self.logger.error(f"Erro no teste de conexão: {e}")
            return False
    
    def create_tables(self):
        """Cria tabelas necessárias"""
        tables_sql = """
        -- Tabela de campanhas
        CREATE TABLE IF NOT EXISTS campaigns (
            id VARCHAR(50) PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            status VARCHAR(50),
            objective VARCHAR(100),
            created_time TIMESTAMP,
            updated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Tabela de métricas de campanhas
        CREATE TABLE IF NOT EXISTS campaign_metrics (
            id SERIAL PRIMARY KEY,
            campaign_id VARCHAR(50) REFERENCES campaigns(id),
            date_start DATE,
            date_stop DATE,
            impressions INTEGER DEFAULT 0,
            clicks INTEGER DEFAULT 0,
            spend DECIMAL(10,2) DEFAULT 0,
            reach INTEGER DEFAULT 0,
            ctr DECIMAL(5,4) DEFAULT 0,
            cpc DECIMAL(10,2) DEFAULT 0,
            cpm DECIMAL(10,2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Tabela de insights de audiência
        CREATE TABLE IF NOT EXISTS audience_insights (
            id SERIAL PRIMARY KEY,
            campaign_id VARCHAR(50) REFERENCES campaigns(id),
            age_range VARCHAR(20),
            gender VARCHAR(10),
            impressions INTEGER DEFAULT 0,
            clicks INTEGER DEFAULT 0,
            spend DECIMAL(10,2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Índices para performance
        CREATE INDEX IF NOT EXISTS idx_campaign_metrics_campaign_id ON campaign_metrics(campaign_id);
        CREATE INDEX IF NOT EXISTS idx_campaign_metrics_date ON campaign_metrics(date_start, date_stop);
        CREATE INDEX IF NOT EXISTS idx_audience_insights_campaign_id ON audience_insights(campaign_id);
        """
        
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            with self.connection.cursor() as cursor:
                cursor.execute(tables_sql)
            
            self.logger.info("Tabelas criadas com sucesso")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao criar tabelas: {e}")
            return False
    
    def insert_campaign(self, campaign_data: Dict[str, Any]) -> bool:
        """Insere dados de campanha"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            sql = """
            INSERT INTO campaigns (id, name, status, objective, created_time)
            VALUES (%(id)s, %(name)s, %(status)s, %(objective)s, %(created_time)s)
            ON CONFLICT (id) DO UPDATE SET
                name = EXCLUDED.name,
                status = EXCLUDED.status,
                objective = EXCLUDED.objective,
                updated_time = CURRENT_TIMESTAMP
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, campaign_data)
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao inserir campanha: {e}")
            return False
    
    def insert_campaign_metrics(self, metrics_data: Dict[str, Any]) -> bool:
        """Insere métricas de campanha"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            sql = """
            INSERT INTO campaign_metrics 
            (campaign_id, date_start, date_stop, impressions, clicks, spend, reach, ctr, cpc, cpm)
            VALUES (%(campaign_id)s, %(date_start)s, %(date_stop)s, %(impressions)s, 
                    %(clicks)s, %(spend)s, %(reach)s, %(ctr)s, %(cpc)s, %(cpm)s)
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, metrics_data)
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao inserir métricas: {e}")
            return False
    
    def get_campaigns(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Busca campanhas do banco"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            sql = """
            SELECT c.*, 
                   COALESCE(SUM(cm.impressions), 0) as total_impressions,
                   COALESCE(SUM(cm.clicks), 0) as total_clicks,
                   COALESCE(SUM(cm.spend), 0) as total_spend,
                   COALESCE(AVG(cm.ctr), 0) as avg_ctr,
                   COALESCE(AVG(cm.cpc), 0) as avg_cpc
            FROM campaigns c
            LEFT JOIN campaign_metrics cm ON c.id = cm.campaign_id
            GROUP BY c.id, c.name, c.status, c.objective, c.created_time, c.updated_time
            ORDER BY c.updated_time DESC
            LIMIT %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (limit,))
                return cursor.fetchall()
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar campanhas: {e}")
            return []
    
    def get_campaign_time_series(self, campaign_id: str) -> List[Dict[str, Any]]:
        """Busca série temporal de uma campanha"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            sql = """
            SELECT date_start as date, impressions, clicks, spend, ctr, cpc, cpm
            FROM campaign_metrics
            WHERE campaign_id = %s
            ORDER BY date_start
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (campaign_id,))
                return cursor.fetchall()
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar série temporal: {e}")
            return []
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do banco"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            with self.connection.cursor() as cursor:
                # Contar campanhas
                cursor.execute("SELECT COUNT(*) FROM campaigns")
                campaigns_count = cursor.fetchone()[0]
                
                # Última atualização
                cursor.execute("SELECT MAX(updated_time) FROM campaigns")
                last_update = cursor.fetchone()[0]
                
                return {
                    'campaigns_count': campaigns_count,
                    'last_update': last_update.strftime('%Y-%m-%d %H:%M:%S') if last_update else 'N/A'
                }
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar estatísticas: {e}")
            return {}
