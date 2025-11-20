"""
Configurações da aplicação
"""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
# Buscar o arquivo .env na raiz do projeto
env_path = Path(__file__).parent.parent.parent / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    # Tentar carregar do diretório atual (para compatibilidade)
    load_dotenv(override=True)

@dataclass
class Settings:
    """Classe para gerenciar configurações da aplicação"""
    
    # Database
    DATABASE_URL: str = os.getenv(
        'DATABASE_URL', 
        'postgresql://user:password@localhost:5432/meta_ads_db'
    )
    
    # Meta API
    META_ACCESS_TOKEN: Optional[str] = os.getenv('META_ACCESS_TOKEN')
    META_APP_ID: Optional[str] = os.getenv('META_APP_ID')
    META_APP_SECRET: Optional[str] = os.getenv('META_APP_SECRET')
    
    # JWT
    JWT_SECRET_KEY: str = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
    JWT_ALGORITHM: str = 'HS256'
    JWT_EXPIRATION_HOURS: int = 24
    
    # Webhook
    WEBHOOK_URL: Optional[str] = os.getenv('WEBHOOK_URL')
    
    # App
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # MinIO/S3 Storage
    MINIO_ENDPOINT: Optional[str] = os.getenv('MINIO_ENDPOINT')
    MINIO_ACCESS_KEY: Optional[str] = os.getenv('MINIO_ACCESS_KEY')
    MINIO_SECRET_KEY: Optional[str] = os.getenv('MINIO_SECRET_KEY')
    MINIO_SECURE: bool = os.getenv('MINIO_SECURE', 'False').lower() == 'true'
    MINIO_BUCKET_NAME: str = os.getenv('MINIO_BUCKET_NAME', 'meta-ads-analyzer')
    MINIO_REGION: Optional[str] = os.getenv('MINIO_REGION')
    
    # OpenAI para Agentes LangGraph
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY')
    
    # LangSmith para Tracing (Opcional)
    LANGSMITH_API_KEY: Optional[str] = os.getenv('LANGSMITH_API_KEY')
    LANGSMITH_PROJECT: Optional[str] = os.getenv('LANGSMITH_PROJECT', 'meta-ads-analyzer')
    
    # Meta Ads - Account ID selecionado (Opcional)
    META_SELECTED_ACCOUNT_ID: Optional[str] = os.getenv('META_SELECTED_ACCOUNT_ID')
    
    # AssemblyAI para transcrição de vídeos
    ASSEMBLYAI_API_KEY: Optional[str] = os.getenv('ASSEMBLYAI_API_KEY')
    ASSEMBLYAI_WEBHOOK_URL: Optional[str] = os.getenv('ASSEMBLYAI_WEBHOOK_URL')
    ASSEMBLYAI_WEBHOOK_SECRET: Optional[str] = os.getenv('ASSEMBLYAI_WEBHOOK_SECRET')
    
    def __post_init__(self):
        """Validações pós-inicialização"""
        if not self.META_ACCESS_TOKEN:
            print("⚠️  META_ACCESS_TOKEN não configurado")
        
        if not self.WEBHOOK_URL:
            print("⚠️  WEBHOOK_URL não configurado")
        
        if not self.MINIO_ENDPOINT:
            print("⚠️  MINIO_ENDPOINT não configurado")
        
        if not self.MINIO_ACCESS_KEY:
            print("⚠️  MINIO_ACCESS_KEY não configurado")
        
        if not self.MINIO_SECRET_KEY:
            print("⚠️  MINIO_SECRET_KEY não configurado")
        
        if not self.OPENAI_API_KEY:
            print("⚠️  OPENAI_API_KEY não configurado - Agentes LangGraph não funcionarão")
        
        if self.LANGSMITH_API_KEY and not self.LANGSMITH_PROJECT:
            print("⚠️  LANGSMITH_API_KEY configurado mas LANGSMITH_PROJECT não definido")
        
        if not self.ASSEMBLYAI_API_KEY:
            print("⚠️  ASSEMBLYAI_API_KEY não configurado - Transcrição de vídeos não funcionará")
