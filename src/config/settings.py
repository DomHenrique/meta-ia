"""
Configurações da aplicação
"""

import os
from typing import Optional
from dataclasses import dataclass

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
    
    def __post_init__(self):
        """Validações pós-inicialização"""
        if not self.META_ACCESS_TOKEN:
            print("⚠️  META_ACCESS_TOKEN não configurado")
        
        if not self.WEBHOOK_URL:
            print("⚠️  WEBHOOK_URL não configurado")
