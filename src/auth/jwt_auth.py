"""
Sistema de autenticação JWT
"""

import jwt
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import streamlit as st

class JWTAuth:
    """Classe para gerenciar autenticação JWT"""
    
    def __init__(self, secret_key: str, algorithm: str = 'HS256'):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expiration_hours = 24
    
    def hash_password(self, password: str) -> str:
        """Hash da senha usando SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def authenticate_user(self, username: str, password: str) -> bool:
        """
        Autentica usuário (implementação simplificada)
        Em produção, consultar banco de dados
        """
        # Usuários demo (em produção, consultar BD)
        demo_users = {
            'admin': self.hash_password('admin123'),
            'user': self.hash_password('user123')
        }
        
        hashed_password = self.hash_password(password)
        
        if username in demo_users and demo_users[username] == hashed_password:
            # Gerar token JWT
            token = self.generate_token(username)
            st.session_state.jwt_token = token
            return True
        
        return False
    
    def generate_token(self, username: str) -> str:
        """Gera token JWT"""
        payload = {
            'username': username,
            'exp': datetime.utcnow() + timedelta(hours=self.expiration_hours),
            'iat': datetime.utcnow()
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verifica e decodifica token JWT"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def is_authenticated(self) -> bool:
        """Verifica se usuário está autenticado"""
        if 'jwt_token' not in st.session_state:
            return False
        
        token = st.session_state.jwt_token
        payload = self.verify_token(token)
        
        return payload is not None
    
    def get_current_user(self) -> Optional[str]:
        """Retorna usuário atual"""
        if 'jwt_token' not in st.session_state:
            return None
        
        token = st.session_state.jwt_token
        payload = self.verify_token(token)
        
        return payload.get('username') if payload else None
    
    def logout(self):
        """Realiza logout do usuário"""
        if 'jwt_token' in st.session_state:
            del st.session_state.jwt_token
        if 'authenticated' in st.session_state:
            del st.session_state.authenticated
