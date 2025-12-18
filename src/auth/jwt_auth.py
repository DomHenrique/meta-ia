"""
Sistema de autenticação JWT
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import streamlit as st
from src.auth.user_manager import UserManager

class JWTAuth:
    """Classe para gerenciar autenticação JWT"""
    
    def __init__(self, secret_key: str, algorithm: str = 'HS256', user_manager: UserManager = None):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expiration_hours = 24
        self.user_manager = user_manager
    
    def authenticate_user(self, username: str, password: str) -> bool:
        """
        Autentica usuário usando UserManager
        """
        if not self.user_manager:
            # Fallback para usuários demo (apenas para desenvolvimento)
            import hashlib
            def hash_password(password: str) -> str:
                return hashlib.sha256(password.encode()).hexdigest()
            
            demo_users = {
                'admin': hash_password('admin123'),
                'user': hash_password('user123')
            }
            
            hashed_password = hash_password(password)
            if username in demo_users and demo_users[username] == hashed_password:
                token = self.generate_token(username)
                st.session_state.jwt_token = token
                return True
            return False
        
        # Usar UserManager para autenticação
        if self.user_manager.authenticate_user(username, password):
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
