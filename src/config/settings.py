"""
Configurações da aplicação
"""

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()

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
    META_SELECTED_ACCOUNT_ID: Optional[str] = os.getenv('META_SELECTED_ACCOUNT_ID')
    
    # JWT
    JWT_SECRET_KEY: str = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
    JWT_ALGORITHM: str = 'HS256'
    JWT_EXPIRATION_HOURS: int = 24
    
    # LangSmith
    LANGSMITH_API_KEY: Optional[str] = os.getenv('LANGSMITH_API_KEY')
    LANGSMITH_PROJECT: Optional[str] = os.getenv('LANGSMITH_PROJECT', 'meta-ads-analyzer')
    
    # OpenAI
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY')
    
    # Email
    EMAIL_HOST: Optional[str] = os.getenv('EMAIL_HOST')
    EMAIL_PORT: Optional[int] = int(os.getenv('EMAIL_PORT', 587))
    EMAIL_USE_TLS: Optional[bool] = os.getenv('EMAIL_USE_TLS', 'true').lower() == 'true'
    EMAIL_HOST_USER: Optional[str] = os.getenv('EMAIL_HOST_USER')
    EMAIL_HOST_PASSWORD: Optional[str] = os.getenv('EMAIL_HOST_PASSWORD')
    EMAIL_FROM: Optional[str] = os.getenv('EMAIL_FROM')
    
    # App
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    def __post_init__(self):
        """Validações pós-inicialização"""
        # Print debug status for verification
        print(f"DEBUG setting loaded: {self.DEBUG}")
        
        if not self.META_ACCESS_TOKEN:
            print("⚠️  META_ACCESS_TOKEN não configurado")
            
        if not self.LANGSMITH_API_KEY:
            print("⚠️  LANGSMITH_API_KEY não configurado")
            
        if not self.OPENAI_API_KEY:
            print("⚠️  OPENAI_API_KEY não configurado")
            
        if not self.EMAIL_HOST_USER:
            print("⚠️  EMAIL_HOST_USER não configurado")
    
    def __post_init__(self):
        """Validações pós-inicialização"""
        if not self.META_ACCESS_TOKEN:
            print("⚠️  META_ACCESS_TOKEN não configurado")
            
        if not self.LANGSMITH_API_KEY:
            print("⚠️  LANGSMITH_API_KEY não configurado")
            
        if not self.OPENAI_API_KEY:
            print("⚠️  OPENAI_API_KEY não configurado")
            
        if not self.EMAIL_HOST_USER:
            print("⚠️  EMAIL_HOST_USER não configurado")
