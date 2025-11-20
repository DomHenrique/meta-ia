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
            msg = str(e)
            self.logger.error(f"Erro ao conectar com banco: {msg}")

            # Se o erro for database does not exist, tentar criar o banco automaticamente
            try:
                if 'does not exist' in msg or 'database "' in msg:
                    from urllib.parse import urlparse, urlunparse

                    parsed = urlparse(self.database_url)
                    # extrair nome do db alvo
                    target_db = parsed.path.lstrip('/') if parsed.path else ''
                    if target_db:
                        self.logger.info(f"Banco '{target_db}' não existe. Tentando criar...")
                        # montar URL para o DB padrão 'postgres'
                        new_path = '/postgres'
                        parsed_maint = parsed._replace(path=new_path)
                        maint_url = urlunparse(parsed_maint)
                        try:
                            maint_conn = psycopg2.connect(maint_url)
                            maint_conn.autocommit = True
                            with maint_conn.cursor() as c:
                                c.execute(f"CREATE DATABASE {psycopg2.extensions.QuotedString(target_db).getquoted().decode()}")
                            maint_conn.close()
                            self.logger.info(f"Banco '{target_db}' criado. Tentando reconectar...")
                            # tentar conectar novamente
                            self.connection = psycopg2.connect(
                                self.database_url,
                                cursor_factory=RealDictCursor
                            )
                            self.connection.autocommit = True
                            return True
                        except Exception as e2:
                            self.logger.error(f"Falha ao criar banco automaticamente: {e2}")
            except Exception:
                pass

            return False

    def ensure_connection(self) -> bool:
        """Garante que exista uma conexão válida com o banco.

        Retorna True se a conexão estiver disponível, caso contrário False.
        """
        try:
            if self.connection and not getattr(self.connection, 'closed', False):
                return True
            return self.connect()
        except Exception as e:
            self.logger.error(f"Erro ao garantir conexão: {e}")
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
        
        -- Tabela de histórico de chat
        CREATE TABLE IF NOT EXISTS chat_messages (
            id SERIAL PRIMARY KEY,
            thread_id VARCHAR(255) NOT NULL,
            user_id VARCHAR(255),
            session_id VARCHAR(255),
            message_role VARCHAR(20) NOT NULL,
            message_content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Tabela de planos de campanha
        CREATE TABLE IF NOT EXISTS campaign_plans (
            id SERIAL PRIMARY KEY,
            plan_id VARCHAR(255) UNIQUE NOT NULL,
            user_id VARCHAR(255),
            plan_data JSONB NOT NULL,
            status VARCHAR(50) DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Índices para performance
        CREATE INDEX IF NOT EXISTS idx_campaign_metrics_campaign_id ON campaign_metrics(campaign_id);
        CREATE INDEX IF NOT EXISTS idx_campaign_metrics_date ON campaign_metrics(date_start, date_stop);
        CREATE INDEX IF NOT EXISTS idx_audience_insights_campaign_id ON audience_insights(campaign_id);
        CREATE INDEX IF NOT EXISTS idx_chat_messages_thread_id ON chat_messages(thread_id);
        CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_messages(created_at);
        CREATE INDEX IF NOT EXISTS idx_campaign_plans_plan_id ON campaign_plans(plan_id);
        CREATE INDEX IF NOT EXISTS idx_campaign_plans_status ON campaign_plans(status);
        CREATE INDEX IF NOT EXISTS idx_campaign_plans_user_id ON campaign_plans(user_id);
        
        -- Tabela de criativos (vídeos e imagens)
        CREATE TABLE IF NOT EXISTS creatives (
            id SERIAL PRIMARY KEY,
            creative_id VARCHAR(255) UNIQUE NOT NULL,
            file_name VARCHAR(255) NOT NULL,
            file_type VARCHAR(50) NOT NULL,
            file_size BIGINT,
            storage_path TEXT,
            storage_url TEXT,
            media_type VARCHAR(20) NOT NULL, -- 'video' ou 'image'
            
            -- Dados de transcrição (para vídeos)
            transcript_id VARCHAR(255),
            transcript_text TEXT,
            transcript_status VARCHAR(50),
            transcript_confidence DECIMAL(5,4),
            
            -- Dados de análise (para imagens)
            analysis_text TEXT,
            analysis_keywords TEXT,
            analysis_quality_score DECIMAL(3,2),
            
            -- Metadados
            metadata JSONB,
            uploaded_by VARCHAR(255),
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            processed_at TIMESTAMP,
            status VARCHAR(50) DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'error'
            retry_count INTEGER DEFAULT 0,
            last_retry_at TIMESTAMP,
            error_message TEXT
        );
        
        -- Índices para criativos
        CREATE INDEX IF NOT EXISTS idx_creatives_creative_id ON creatives(creative_id);
        CREATE INDEX IF NOT EXISTS idx_creatives_media_type ON creatives(media_type);
        CREATE INDEX IF NOT EXISTS idx_creatives_status ON creatives(status);
        CREATE INDEX IF NOT EXISTS idx_creatives_uploaded_at ON creatives(uploaded_at);
        """
        
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para criar tabelas.")
                return False
            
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
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para inserir campanha.")
                return False
            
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
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para inserir métricas.")
                return False
            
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
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar campanhas.")
                return []
            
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
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar série temporal.")
                return []
            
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

    def get_time_series_aggregated(
        self,
        campaign_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = 'day'
    ) -> List[Dict[str, Any]]:
        """Wrapper que delega para `MetricsService.get_time_series_aggregated`.

        Mantemos o método aqui para compatibilidade com o restante do código,
        mas a implementação real vive em `src.services.metrics_service`.
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para delegar time series agregada.")
                return []

            from src.services.metrics_service import MetricsService
            svc = MetricsService(self.connection)
            return svc.get_time_series_aggregated(campaign_id=campaign_id, start_date=start_date, end_date=end_date, period=period)
        except Exception as e:
            self.logger.error(f"Erro ao delegar time series agregada: {e}")
            return []

    def get_aggregate_metrics(
        self,
        campaign_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Delegador para `MetricsService.get_aggregate_metrics`."""
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para delegar métricas agregadas.")
                return {'total_impressions': 0, 'total_clicks': 0, 'total_spend': 0.0, 'avg_ctr': 0.0, 'avg_cpc': 0.0}

            from src.services.metrics_service import MetricsService
            svc = MetricsService(self.connection)
            return svc.get_aggregate_metrics(campaign_id=campaign_id, start_date=start_date, end_date=end_date)
        except Exception as e:
            self.logger.error(f"Erro ao delegar métricas agregadas: {e}")
            return {'total_impressions': 0, 'total_clicks': 0, 'total_spend': 0.0, 'avg_ctr': 0.0, 'avg_cpc': 0.0}
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do banco"""
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar estatísticas.")
                return {}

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
    
    def save_chat_message(
        self,
        thread_id: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        message_role: str = "user",
        message_content: str = ""
    ) -> bool:
        """
        Salva uma mensagem do chat no banco de dados
        
        Args:
            thread_id: ID único da conversa/thread
            user_id: ID do usuário (opcional)
            session_id: ID da sessão (opcional)
            message_role: Role da mensagem ('user' ou 'assistant')
            message_content: Conteúdo da mensagem
        
        Returns:
            True se salvo com sucesso, False caso contrário
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para salvar mensagem do chat.")
                return False
            
            sql = """
            INSERT INTO chat_messages (thread_id, user_id, session_id, message_role, message_content)
            VALUES (%(thread_id)s, %(user_id)s, %(session_id)s, %(message_role)s, %(message_content)s)
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, {
                    'thread_id': thread_id,
                    'user_id': user_id,
                    'session_id': session_id,
                    'message_role': message_role,
                    'message_content': message_content
                })
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao salvar mensagem do chat: {e}")
            return False
    
    def get_chat_history(
        self,
        thread_id: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Recupera histórico de chat para um thread_id
        
        Args:
            thread_id: ID único da conversa/thread
            limit: Número máximo de mensagens a retornar
        
        Returns:
            Lista de mensagens ordenadas por data
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar histórico de chat.")
                return []
            
            sql = """
            SELECT thread_id, user_id, session_id, message_role, message_content, created_at
            FROM chat_messages
            WHERE thread_id = %s
            ORDER BY created_at ASC
            LIMIT %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (thread_id, limit))
                return cursor.fetchall()
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar histórico de chat: {e}")
            return []
    
    def delete_chat_history(self, thread_id: str) -> bool:
        """
        Deleta todo o histórico de chat para um thread_id
        
        Args:
            thread_id: ID único da conversa/thread
        
        Returns:
            True se deletado com sucesso, False caso contrário
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para deletar histórico de chat.")
                return False
            
            sql = "DELETE FROM chat_messages WHERE thread_id = %s"
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (thread_id,))
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao deletar histórico de chat: {e}")
            return False
    
    def save_campaign_plan(
        self,
        plan_id: str,
        plan_data: Dict[str, Any],
        user_id: Optional[str] = None,
        status: str = "pending"
    ) -> bool:
        """
        Salva um plano de campanha no banco de dados
        
        Args:
            plan_id: ID único do plano
            plan_data: Dados do plano em formato JSON
            user_id: ID do usuário que criou o plano (opcional)
            status: Status do plano ('pending', 'approved', 'rejected', 'executed')
        
        Returns:
            True se salvo com sucesso, False caso contrário
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para salvar plano de campanha.")
                return False
            
            import json
            
            sql = """
            INSERT INTO campaign_plans (plan_id, user_id, plan_data, status)
            VALUES (%(plan_id)s, %(user_id)s, %(plan_data)s::jsonb, %(status)s)
            ON CONFLICT (plan_id) DO UPDATE SET
                plan_data = EXCLUDED.plan_data,
                status = EXCLUDED.status,
                updated_at = CURRENT_TIMESTAMP
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, {
                    'plan_id': plan_id,
                    'user_id': user_id,
                    'plan_data': json.dumps(plan_data),
                    'status': status
                })
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao salvar plano de campanha: {e}")
            return False
    
    def get_campaign_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """
        Recupera um plano de campanha pelo ID
        
        Args:
            plan_id: ID único do plano
        
        Returns:
            Dicionário com dados do plano ou None se não encontrado
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para obter plano de campanha.")
                return None
            
            sql = """
            SELECT plan_id, user_id, plan_data, status, created_at, updated_at
            FROM campaign_plans
            WHERE plan_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (plan_id,))
                result = cursor.fetchone()
                
                if result:
                    import json
                    return {
                        'plan_id': result['plan_id'],
                        'user_id': result['user_id'],
                        'plan_data': result['plan_data'] if isinstance(result['plan_data'], dict) else json.loads(result['plan_data']),
                        'status': result['status'],
                        'created_at': result['created_at'],
                        'updated_at': result['updated_at']
                    }
            
            return None
        except Exception as e:
            self.logger.error(f"Erro ao buscar plano de campanha: {e}")
            return None
    
    def update_campaign_plan_status(
        self,
        plan_id: str,
        status: str
    ) -> bool:
        """
        Atualiza o status de um plano de campanha
        
        Args:
            plan_id: ID único do plano
            status: Novo status ('pending', 'approved', 'rejected', 'executed')
        
        Returns:
            True se atualizado com sucesso, False caso contrário
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para atualizar status do plano.")
                return False
            
            sql = """
            UPDATE campaign_plans
            SET status = %s, updated_at = CURRENT_TIMESTAMP
            WHERE plan_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (status, plan_id))
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao atualizar status do plano: {e}")
            return False
    
    def get_pending_campaign_plans(
        self,
        user_id: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recupera planos de campanha pendentes de aprovação
        
        Args:
            user_id: Filtrar por usuário (opcional)
            limit: Número máximo de planos a retornar
        
        Returns:
            Lista de planos pendentes
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar planos pendentes.")
                return []
            
            import json
            
            if user_id:
                sql = """
                SELECT plan_id, user_id, plan_data, status, created_at, updated_at
                FROM campaign_plans
                WHERE status = 'pending' AND user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
                """
                params = (user_id, limit)
            else:
                sql = """
                SELECT plan_id, user_id, plan_data, status, created_at, updated_at
                FROM campaign_plans
                WHERE status = 'pending'
                ORDER BY created_at DESC
                LIMIT %s
                """
                params = (limit,)
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, params)
                results = cursor.fetchall()
                
                plans = []
                for result in results:
                    plans.append({
                        'plan_id': result['plan_id'],
                        'user_id': result['user_id'],
                        'plan_data': result['plan_data'] if isinstance(result['plan_data'], dict) else json.loads(result['plan_data']),
                        'status': result['status'],
                        'created_at': result['created_at'],
                        'updated_at': result['updated_at']
                    })
                
                return plans
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar planos pendentes: {e}")
            return []
    
    def save_creative(
        self,
        creative_id: str,
        file_name: str,
        file_type: str,
        file_size: int,
        storage_path: str,
        storage_url: Optional[str],
        media_type: str,
        uploaded_by: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Salva informações de um criativo no banco de dados
        
        Args:
            creative_id: ID único do criativo
            file_name: Nome do arquivo
            file_type: Tipo do arquivo (ex: video/mp4, image/jpeg)
            file_size: Tamanho do arquivo em bytes
            storage_path: Caminho no storage (MinIO)
            storage_url: URL pública do arquivo (opcional)
            media_type: Tipo de mídia ('video' ou 'image')
            uploaded_by: Usuário que fez upload
            metadata: Metadados adicionais
        
        Returns:
            True se salvo com sucesso
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para salvar criativo.")
                return False
            
            import json
            
            sql = """
            INSERT INTO creatives 
            (creative_id, file_name, file_type, file_size, storage_path, storage_url, 
             media_type, uploaded_by, metadata, status)
            VALUES (%(creative_id)s, %(file_name)s, %(file_type)s, %(file_size)s, 
                    %(storage_path)s, %(storage_url)s, %(media_type)s, %(uploaded_by)s, 
                    %(metadata)s::jsonb, 'pending')
            ON CONFLICT (creative_id) DO UPDATE SET
                file_name = EXCLUDED.file_name,
                file_type = EXCLUDED.file_type,
                file_size = EXCLUDED.file_size,
                storage_path = EXCLUDED.storage_path,
                storage_url = EXCLUDED.storage_url
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, {
                    'creative_id': creative_id,
                    'file_name': file_name,
                    'file_type': file_type,
                    'file_size': file_size,
                    'storage_path': storage_path,
                    'storage_url': storage_url,
                    'media_type': media_type,
                    'uploaded_by': uploaded_by,
                    'metadata': json.dumps(metadata) if metadata else None
                })
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao salvar criativo: {e}")
            return False
    
    def update_creative_transcription(
        self,
        creative_id: str,
        transcript_id: str,
        transcript_text: Optional[str] = None,
        transcript_status: Optional[str] = None,
        transcript_confidence: Optional[float] = None
    ) -> bool:
        """
        Atualiza informações de transcrição de um criativo (vídeo)
        
        Args:
            creative_id: ID do criativo
            transcript_id: ID da transcrição
            transcript_text: Texto transcrito
            transcript_status: Status da transcrição
            transcript_confidence: Confiança da transcrição
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para atualizar transcrição.")
                return False
            
            sql = """
            UPDATE creatives
            SET transcript_id = %s,
                transcript_text = %s,
                transcript_status = %s,
                transcript_confidence = %s,
                processed_at = CURRENT_TIMESTAMP,
                status = CASE 
                    WHEN %s = 'completed' THEN 'completed'
                    WHEN %s = 'error' THEN 'error'
                    ELSE 'processing'
                END
            WHERE creative_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (
                    transcript_id,
                    transcript_text,
                    transcript_status,
                    transcript_confidence,
                    transcript_status,
                    transcript_status,
                    creative_id
                ))
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao atualizar transcrição: {e}")
            return False
    
    def update_creative_analysis(
        self,
        creative_id: str,
        analysis_text: str,
        analysis_keywords: Optional[str] = None,
        analysis_quality_score: Optional[float] = None
    ) -> bool:
        """
        Atualiza informações de análise de um criativo (imagem)
        
        Args:
            creative_id: ID do criativo
            analysis_text: Texto da análise
            analysis_keywords: Palavras-chave extraídas
            analysis_quality_score: Score de qualidade (0-1)
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para atualizar análise.")
                return False
            
            sql = """
            UPDATE creatives
            SET analysis_text = %s,
                analysis_keywords = %s,
                analysis_quality_score = %s,
                processed_at = CURRENT_TIMESTAMP,
                status = 'completed'
            WHERE creative_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (
                    analysis_text,
                    analysis_keywords,
                    analysis_quality_score,
                    creative_id
                ))
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao atualizar análise: {e}")
            return False
    
    def get_creative(self, creative_id: str) -> Optional[Dict[str, Any]]:
        """
        Recupera um criativo pelo ID
        
        Args:
            creative_id: ID do criativo
        
        Returns:
            Dicionário com dados do criativo ou None
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar criativo.")
                return None
            
            import json
            
            sql = """
            SELECT creative_id, file_name, file_type, file_size, storage_path, storage_url,
                   media_type, transcript_id, transcript_text, transcript_status, transcript_confidence,
                   analysis_text, analysis_keywords, analysis_quality_score,
                   metadata, uploaded_by, uploaded_at, processed_at, status
            FROM creatives
            WHERE creative_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (creative_id,))
                result = cursor.fetchone()
                
                if result:
                    return {
                        'creative_id': result['creative_id'],
                        'file_name': result['file_name'],
                        'file_type': result['file_type'],
                        'file_size': result['file_size'],
                        'storage_path': result['storage_path'],
                        'storage_url': result['storage_url'],
                        'media_type': result['media_type'],
                        'transcript_id': result['transcript_id'],
                        'transcript_text': result['transcript_text'],
                        'transcript_status': result['transcript_status'],
                        'transcript_confidence': result['transcript_confidence'],
                        'analysis_text': result['analysis_text'],
                        'analysis_keywords': result['analysis_keywords'],
                        'analysis_quality_score': result['analysis_quality_score'],
                        'metadata': result['metadata'] if isinstance(result['metadata'], dict) else json.loads(result['metadata']) if result['metadata'] else None,
                        'uploaded_by': result['uploaded_by'],
                        'uploaded_at': result['uploaded_at'],
                        'processed_at': result['processed_at'],
                        'status': result['status']
                    }
            
            return None
        except Exception as e:
            self.logger.error(f"Erro ao buscar criativo: {e}")
            return None
    
    def list_creatives(
        self,
        media_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Lista criativos com filtros opcionais
        
        Args:
            media_type: Filtrar por tipo ('video' ou 'image')
            status: Filtrar por status
            limit: Número máximo de resultados
        
        Returns:
            Lista de criativos
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para listar criativos.")
                return []
            
            import json
            
            conditions = []
            params = []
            
            if media_type:
                conditions.append("media_type = %s")
                params.append(media_type)
            
            if status:
                conditions.append("status = %s")
                params.append(status)
            
            where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
            params.append(limit)
            
            sql = f"""
            SELECT creative_id, file_name, file_type, file_size, storage_path, storage_url,
                   media_type, transcript_id, transcript_status,
                   analysis_text, analysis_keywords, analysis_quality_score,
                   uploaded_by, uploaded_at, processed_at, status
            FROM creatives
            {where_clause}
            ORDER BY uploaded_at DESC
            LIMIT %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, params)
                results = cursor.fetchall()
                
                creatives = []
                for result in results:
                    creatives.append({
                        'creative_id': result['creative_id'],
                        'file_name': result['file_name'],
                        'file_type': result['file_type'],
                        'file_size': result['file_size'],
                        'storage_path': result['storage_path'],
                        'storage_url': result['storage_url'],
                        'media_type': result['media_type'],
                        'transcript_id': result['transcript_id'],
                        'transcript_status': result['transcript_status'],
                        'analysis_text': result['analysis_text'],
                        'analysis_keywords': result['analysis_keywords'],
                        'analysis_quality_score': result['analysis_quality_score'],
                        'uploaded_by': result['uploaded_by'],
                        'uploaded_at': result['uploaded_at'],
                        'processed_at': result['processed_at'],
                        'status': result['status']
                    })
                
                return creatives
        
        except Exception as e:
            self.logger.error(f"Erro ao listar criativos: {e}")
            return []
    
    def update_creative_retry(
        self,
        creative_id: str,
        retry_count: int,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Atualiza contador de retry e mensagem de erro para um criativo
        
        Args:
            creative_id: ID do criativo
            retry_count: Número de tentativas
            error_message: Mensagem de erro (opcional)
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para atualizar retry do criativo.")
                return False
            
            sql = """
            UPDATE creatives
            SET retry_count = %s,
                last_retry_at = CURRENT_TIMESTAMP,
                error_message = %s
            WHERE creative_id = %s
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (retry_count, error_message, creative_id))
            
            return True
        except Exception as e:
            self.logger.error(f"Erro ao atualizar retry: {e}")
            return False
    
    def get_failed_creatives(self, max_retries: int = 3) -> List[Dict[str, Any]]:
        """
        Busca criativos que falharam e ainda podem ser reprocessados
        
        Args:
            max_retries: Número máximo de tentativas permitidas
        
        Returns:
            Lista de criativos que falharam
        """
        try:
            if not self.ensure_connection():
                self.logger.error("Não foi possível conectar ao banco para buscar criativos falhados.")
                return []
            
            sql = """
            SELECT creative_id, file_name, media_type, transcript_id, 
                   transcript_status, status, retry_count, error_message
            FROM creatives
            WHERE status = 'error' 
              AND retry_count < %s
              AND (last_retry_at IS NULL OR last_retry_at < NOW() - INTERVAL '1 hour')
            ORDER BY uploaded_at DESC
            LIMIT 50
            """
            
            with self.connection.cursor() as cursor:
                cursor.execute(sql, (max_retries,))
                results = cursor.fetchall()
                
                return [
                    {
                        'creative_id': r['creative_id'],
                        'file_name': r['file_name'],
                        'media_type': r['media_type'],
                        'transcript_id': r['transcript_id'],
                        'transcript_status': r['transcript_status'],
                        'status': r['status'],
                        'retry_count': r['retry_count'],
                        'error_message': r['error_message']
                    }
                    for r in results
                ]
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar criativos falhados: {e}")
            return []
