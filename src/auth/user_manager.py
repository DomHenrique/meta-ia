"""
Gerenciador de usuários
"""

import bcrypt
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from src.database.db_manager import DatabaseManager
from src.utils.email_manager import EmailManager
import logging
import os

class UserManager:
    """Classe para gerenciar operações de usuários"""
    
    # Domínios permitidos para registro (configurável)
    ALLOWED_DOMAINS = os.getenv('ALLOWED_DOMAINS', '').split(',') if os.getenv('ALLOWED_DOMAINS') else []
    
    def __init__(self, db_manager: DatabaseManager = None, email_manager: EmailManager = None, mock_mode: bool = False):
        self.db_manager = db_manager
        self.email_manager = email_manager
        self.mock_mode = mock_mode
        self.mock_users = {}  # Apenas para modo mock
        self.mock_reset_tokens = {}  # Apenas para modo mock
        self.mock_verification_tokens = {}  # Apenas para modo mock
        self.setup_logging()
        
    def setup_logging(self):
        """Configura logging"""
        # Verificar se o modo debug está ativado
        debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
        log_level = logging.DEBUG if debug_mode else logging.INFO
        
        logging.basicConfig(level=log_level)
        self.logger = logging.getLogger(__name__)
        self.logger.debug(f"[DEBUG] Logging configurado com nível: {log_level}")
        
    def create_users_table(self) -> bool:
        """Cria tabela de usuários"""
        if self.mock_mode:
            self.logger.info("Modo mock: tabela de usuários não criada (não é necessário)")
            return True
            
        table_sql = """
        -- Tabela de usuários
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT FALSE,
            email_verified BOOLEAN DEFAULT FALSE,
            role VARCHAR(20) DEFAULT 'user'  -- 'admin', 'user', 'viewer'
        );
        
        CREATE TABLE IF NOT EXISTS email_verification_tokens (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            token VARCHAR(100) UNIQUE NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            used BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            token VARCHAR(100) UNIQUE NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            used BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
            
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(table_sql)
            
            self.logger.info("Tabelas de usuários e tokens de redefinição de senha criadas com sucesso")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao criar tabelas de usuários: {e}")
            return False
            
    def is_domain_allowed(self, email: str) -> bool:
        """Verifica se o domínio do email é permitido para registro"""
        if not self.ALLOWED_DOMAINS:
            # Se não há domínios configurados, permitir todos
            return True
            
        email_domain = email.split('@')[-1].lower()
        return email_domain in [domain.lower().strip() for domain in self.ALLOWED_DOMAINS]
        
    def hash_password(self, password: str) -> str:
        """Gera hash da senha"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verifica se senha corresponde ao hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        
    def generate_verification_token(self, user_id: int) -> Optional[str]:
        """Gera token de verificação de email"""
        self.logger.debug(f"[DEBUG] Gerando token de verificação para usuário ID: {user_id}")
        
        if self.mock_mode:
            self.logger.debug("[DEBUG] Modo mock ativado para geração de token")
            token = secrets.token_urlsafe(32)
            expires_at = datetime.utcnow() + timedelta(hours=24)
            self.mock_verification_tokens[token] = {
                'user_id': user_id,
                'expires_at': expires_at,
                'used': False
            }
            self.logger.debug(f"[DEBUG] Token gerado (modo mock): {token}")
            return token
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.logger.debug("[DEBUG] Conectando ao banco de dados para geração de token")
                self.db_manager.connect()
                
            token = secrets.token_urlsafe(32)
            expires_at = datetime.utcnow() + timedelta(hours=24)
            self.logger.debug(f"[DEBUG] Token gerado: {token}")
            
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO email_verification_tokens (user_id, token, expires_at) VALUES (%s, %s, %s) RETURNING token",
                    (user_id, token, expires_at)
                )
                result = cursor.fetchone()
                if result:
                    # Converter tupla em dicionário se necessário
                    if isinstance(result, (tuple, list)):
                        token_result = result[0]
                    else:
                        token_result = result.get('token') if hasattr(result, 'get') else result['token']
                else:
                    token_result = None
                self.logger.debug(f"[DEBUG] Token inserido no banco de dados: {token_result}")
                return token_result
                
        except Exception as e:
            self.logger.error(f"Erro ao gerar token de verificação de email: {e}")
            return None
            
    def validate_verification_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida token de verificação de email"""
        self.logger.debug(f"[DEBUG] Validando token de verificação: {token}")
        
        if self.mock_mode:
            self.logger.debug("[DEBUG] Modo mock ativado para validação de token")
            token_data = self.mock_verification_tokens.get(token)
            if not token_data:
                self.logger.debug("[DEBUG] Token não encontrado no modo mock")
                return None
                
            if token_data['used']:
                self.logger.debug("[DEBUG] Token já foi usado")
                return None
                
            if token_data['expires_at'] < datetime.utcnow():
                self.logger.debug("[DEBUG] Token expirado")
                return None
                
            # Buscar usuário associado
            self.logger.debug("[DEBUG] Buscando usuário associado ao token")
            for user in self.mock_users.values():
                if user.get('id') == token_data['user_id']:
                    self.logger.debug(f"[DEBUG] Usuário encontrado: {user.get('username')}")
                    return {
                        'token': token,
                        'user_id': token_data['user_id'],
                        'username': user.get('username'),
                        'email': user.get('email')
                    }
                    
            self.logger.debug("[DEBUG] Usuário associado ao token não encontrado")
            return None
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.logger.debug("[DEBUG] Conectando ao banco de dados para validação de token")
                self.db_manager.connect()
                
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT evt.token, evt.user_id, evt.expires_at, evt.used, u.username, u.email
                    FROM email_verification_tokens evt
                    JOIN users u ON evt.user_id = u.id
                    WHERE evt.token = %s
                """, (token,))
                
                result = cursor.fetchone()
                if not result:
                    self.logger.debug("[DEBUG] Token não encontrado no banco de dados")
                    return None
                
                # Converter tupla em dicionário se necessário
                if isinstance(result, (tuple, list)):
                    token_dict = {
                        'token': result[0],
                        'user_id': result[1],
                        'expires_at': result[2],
                        'used': result[3],
                        'username': result[4],
                        'email': result[5]
                    }
                else:
                    token_dict = result
                    
                self.logger.debug(f"[DEBUG] Token encontrado no banco de dados")
                self.logger.debug(f"[DEBUG] Token usado: {token_dict['used']}")
                self.logger.debug(f"[DEBUG] Token expira em: {token_dict['expires_at']}")
                self.logger.debug(f"[DEBUG] Data/hora atual: {datetime.utcnow()}")
                
                if token_dict['used']:
                    self.logger.debug("[DEBUG] Token já foi usado")
                    return None
                    
                if token_dict['expires_at'] < datetime.utcnow():
                    self.logger.debug("[DEBUG] Token expirado")
                    return None
                    
                self.logger.debug(f"[DEBUG] Token válido para usuário: {token_dict['username']}")
                return {
                    'token': token_dict['token'],
                    'user_id': token_dict['user_id'],
                    'username': token_dict['username'],
                    'email': token_dict['email']
                }
                
        except Exception as e:
            self.logger.error(f"Erro ao validar token de verificação de email: {e}")
            return None
            
    def verify_email(self, token: str) -> bool:
        """Verifica o email do usuário usando o token"""
        self.logger.debug(f"[DEBUG] Iniciando verificação de email com token: {token}")
        
        # Validar token
        token_data = self.validate_verification_token(token)
        if not token_data:
            self.logger.debug("[DEBUG] Token inválido ou expirado")
            return False
            
        user_id = token_data['user_id']
        self.logger.debug(f"[DEBUG] Token válido para usuário ID: {user_id}")
        
        if self.mock_mode:
            self.logger.debug("[DEBUG] Modo mock ativado para verificação de email")
            # Atualizar status de verificação no modo mock
            # Encontrar usuário e atualizar status
            user_found = False
            for user in self.mock_users.values():
                if user.get('id') == user_id:
                    user['email_verified'] = True
                    user['is_active'] = True
                    user_found = True
                    self.logger.debug(f"[DEBUG] Status do usuário atualizado (modo mock): email_verified={user['email_verified']}, is_active={user['is_active']}")
                    break
                    
            if not user_found:
                self.logger.debug("[DEBUG] Usuário não encontrado no modo mock")
                return False
                    
            # Marcar token como usado
            if token in self.mock_verification_tokens:
                self.mock_verification_tokens[token]['used'] = True
                self.logger.debug("[DEBUG] Token marcado como usado (modo mock)")
                
            return True
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.logger.debug("[DEBUG] Conectando ao banco de dados para verificação de email")
                self.db_manager.connect()
                
            # Atualizar status do usuário
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET email_verified = TRUE, is_active = TRUE WHERE id = %s",
                    (user_id,)
                )
                self.logger.debug(f"[DEBUG] Status do usuário atualizado no banco de dados: email_verified=TRUE, is_active=TRUE")
                
            # Marcar token como usado
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE email_verification_tokens SET used = TRUE WHERE token = %s",
                    (token,)
                )
                self.logger.debug("[DEBUG] Token marcado como usado no banco de dados")
                
            self.logger.info(f"Email verificado com sucesso para o usuário {user_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao verificar email: {e}")
            return False
            
    def send_verification_email(self, email: str, username: str, verification_token: str) -> bool:
        """Envia email de verificação"""
        self.logger.debug(f"[DEBUG] Preparando envio de email de verificação para: {email}")
        
        # Em uma implementação real, você precisaria de uma URL real para a página de verificação
        verification_url = f"http://localhost:8501/verify-email?token={verification_token}"
        self.logger.debug(f"[DEBUG] URL de verificação: {verification_url}")
        
        subject = "Verificação de Email - Meta Ads Analyzer"
        
        # Corpo do email em texto simples
        text_body = f"""
        Olá {username},
        
        Obrigado por se registrar no Meta Ads Analyzer!
        
        Para ativar sua conta, clique no link abaixo:
        {verification_url}
        
        Este link expirará em 24 horas.
        
        Se você não se registrou no Meta Ads Analyzer, ignore este email.
        
        Atenciosamente,
        Equipe Meta Ads Analyzer
        """
        
        # Corpo do email em HTML
        html_body = f"""
        <html>
          <body>
            <h2>Verificação de Email - Meta Ads Analyzer</h2>
            <p>Olá <strong>{username}</strong>,</p>
            <p>Obrigado por se registrar no Meta Ads Analyzer!</p>
            <p>Para ativar sua conta, clique no botão abaixo:</p>
            <p>
              <a href="{verification_url}" 
                 style="background-color: #007bff; color: white; padding: 10px 20px; 
                        text-decoration: none; border-radius: 5px; display: inline-block;">
                Verificar Email
              </a>
            </p>
            <p>Este link expirará em 24 horas.</p>
            <p>Se você não se registrou no Meta Ads Analyzer, ignore este email.</p>
            <br>
            <p>Atenciosamente,<br>Equipe Meta Ads Analyzer</p>
          </body>
        </html>
        """
        
        # Enviar email (prefere HTML se disponível)
        if self.email_manager:
            self.logger.debug("[DEBUG] Enviando email através do EmailManager")
            result = self.email_manager.send_email(email, subject, html_body)
            self.logger.debug(f"[DEBUG] Resultado do envio do email: {'Sucesso' if result else 'Falha'}")
            return result
        else:
            self.logger.warning("EmailManager não configurado - não é possível enviar email de verificação")
            return False
        
    def create_user(self, username: str, email: str, password: str, role: str = 'user') -> bool:
        """Cria novo usuário"""
        self.logger.debug(f"[DEBUG] Iniciando criação de usuário: {username} ({email})")
        
        # Verificar se o domínio é permitido
        if not self.is_domain_allowed(email):
            self.logger.warning(f"Domínio do email {email} não é permitido para registro")
            return False
            
        # Validar role
        if role not in ['admin', 'user', 'viewer']:
            self.logger.warning(f"Role inválido: {role}")
            return False
            
        if self.mock_mode:
            self.logger.debug("[DEBUG] Modo mock ativado")
            # Verificar se usuário já existe no modo mock
            if username in self.mock_users or email in [u['email'] for u in self.mock_users.values()]:
                self.logger.warning(f"Usuário {username} ou email {email} já existe")
                return False
                
            # Criar hash da senha e armazenar usuário em memória
            password_hash = self.hash_password(password)
            self.mock_users[username] = {
                'id': len(self.mock_users) + 1,  # Simple ID generation for mock
                'username': username,
                'email': email,
                'password_hash': password_hash,
                'is_active': False,  # Inicialmente inativo até verificação de email
                'email_verified': False,
                'role': role
            }
            self.logger.info(f"Usuário {username} criado com sucesso (modo mock)")
            return True
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.logger.debug("[DEBUG] Conectando ao banco de dados")
                self.db_manager.connect()
                
            # Verificar se usuário já existe
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM users WHERE username = %s OR email = %s", 
                    (username, email)
                )
                if cursor.fetchone():
                    self.logger.warning(f"Usuário {username} ou email {email} já existe")
                    return False
                    
            # Criar hash da senha
            password_hash = self.hash_password(password)
            
            # Inserir novo usuário (inicialmente inativo)
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, %s) RETURNING id",
                    (username, email, password_hash, role)
                )
                result = cursor.fetchone()
                if result:
                    # Converter tupla em dicionário se necessário
                    if isinstance(result, (tuple, list)):
                        user_id = result[0]
                    else:
                        user_id = result.get('id') if hasattr(result, 'get') else result['id']
                else:
                    user_id = None
                self.logger.debug(f"[DEBUG] Usuário inserido no banco de dados com ID: {user_id}")
                
            # Gerar e enviar token de verificação de email
            if user_id:
                self.logger.debug(f"[DEBUG] Gerando token de verificação para usuário ID: {user_id}")
                verification_token = self.generate_verification_token(user_id)
                if verification_token:
                    self.logger.debug(f"[DEBUG] Token gerado: {verification_token}")
                    self.logger.debug(f"[DEBUG] Enviando email de verificação para: {email}")
                    email_sent = self.send_verification_email(email, username, verification_token)
                    self.logger.debug(f"[DEBUG] Status do envio do email: {'Sucesso' if email_sent else 'Falha'}")
                else:
                    self.logger.error("[DEBUG] Falha ao gerar token de verificação")
            else:
                self.logger.error("[DEBUG] ID de usuário não encontrado após criação")
                
            self.logger.info(f"Usuário {username} criado com sucesso")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao criar usuário {username}: {e}")
            return False
            
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Busca usuário pelo nome de usuário"""
        if self.mock_mode:
            return self.mock_users.get(username)
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
                
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, username, email, password_hash, is_active, email_verified, role FROM users WHERE username = %s",
                    (username,)
                )
                result = cursor.fetchone()
                if result:
                    # Converter tupla em dicionário se necessário
                    if isinstance(result, (tuple, list)):
                        return {
                            'id': result[0],
                            'username': result[1],
                            'email': result[2],
                            'password_hash': result[3],
                            'is_active': result[4],
                            'email_verified': result[5],
                            'role': result[6]
                        }
                    return result
                return None
        except Exception as e:
            self.logger.error(f"Erro ao buscar usuário {username}: {e}")
            return None
            
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Busca usuário pelo email"""
        if self.mock_mode:
            for user in self.mock_users.values():
                if user['email'] == email:
                    return user
            return None
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
                
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, username, email, password_hash, is_active, email_verified, role FROM users WHERE email = %s",
                    (email,)
                )
                result = cursor.fetchone()
                if result:
                    # Converter tupla em dicionário se necessário
                    if isinstance(result, (tuple, list)):
                        return {
                            'id': result[0],
                            'username': result[1],
                            'email': result[2],
                            'password_hash': result[3],
                            'is_active': result[4],
                            'email_verified': result[5],
                            'role': result[6]
                        }
                    return result
                return None
        except Exception as e:
            self.logger.error(f"Erro ao buscar usuário com email {email}: {e}")
            return None
            
    def authenticate_user(self, username: str, password: str) -> bool:
        """Autentica usuário"""
        user = self.get_user_by_username(username)
        
        if not user or not user.get('is_active') or not user.get('email_verified'):
            return False
            
        return self.verify_password(password, user['password_hash'])
        
    def generate_reset_token(self, user_id: int) -> Optional[str]:
        """Gera token de redefinição de senha"""
        if self.mock_mode:
            token = secrets.token_urlsafe(32)
            expires_at = datetime.utcnow() + timedelta(hours=1)
            self.mock_reset_tokens[token] = {
                'user_id': user_id,
                'expires_at': expires_at,
                'used': False
            }
            return token
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
                
            token = secrets.token_urlsafe(32)
            expires_at = datetime.utcnow() + timedelta(hours=1)
            
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO password_reset_tokens (user_id, token, expires_at) VALUES (%s, %s, %s) RETURNING token",
                    (user_id, token, expires_at)
                )
                result = cursor.fetchone()
                if result:
                    # Converter tupla em dicionário se necessário
                    if isinstance(result, (tuple, list)):
                        return result[0]
                    else:
                        return result.get('token') if hasattr(result, 'get') else result['token']
                return None
                
        except Exception as e:
            self.logger.error(f"Erro ao gerar token de redefinição de senha: {e}")
            return None
            
    def validate_reset_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida token de redefinição de senha"""
        if self.mock_mode:
            token_data = self.mock_reset_tokens.get(token)
            if not token_data:
                return None
                
            if token_data['used']:
                return None
                
            if token_data['expires_at'] < datetime.utcnow():
                return None
                
            # Buscar usuário associado
            for user in self.mock_users.values():
                if user.get('id') == token_data['user_id']:
                    return {
                        'token': token,
                        'user_id': token_data['user_id'],
                        'user': user
                    }
                    
            return None
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
                
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT prt.token, prt.user_id, prt.expires_at, prt.used, u.username, u.email
                    FROM password_reset_tokens prt
                    JOIN users u ON prt.user_id = u.id
                    WHERE prt.token = %s
                """, (token,))
                
                result = cursor.fetchone()
                if not result:
                    return None
                
                # Converter tupla em dicionário se necessário
                if isinstance(result, (tuple, list)):
                    reset_dict = {
                        'token': result[0],
                        'user_id': result[1],
                        'expires_at': result[2],
                        'used': result[3],
                        'username': result[4],
                        'email': result[5]
                    }
                else:
                    reset_dict = result
                    
                if reset_dict['used']:
                    return None
                    
                if reset_dict['expires_at'] < datetime.utcnow():
                    return None
                    
                return {
                    'token': reset_dict['token'],
                    'user_id': reset_dict['user_id'],
                    'username': reset_dict['username'],
                    'email': reset_dict['email']
                }
                
        except Exception as e:
            self.logger.error(f"Erro ao validar token de redefinição de senha: {e}")
            return None
            
    def reset_password(self, token: str, new_password: str) -> bool:
        """Redefine a senha do usuário usando o token"""
        # Validar token
        token_data = self.validate_reset_token(token)
        if not token_data:
            return False
            
        user_id = token_data['user_id']
        
        # Verificar se o usuário tem email verificado
        user = self.get_user_by_email(token_data['email'])
        if not user or not user.get('email_verified'):
            return False
        
        if self.mock_mode:
            # Atualizar senha no modo mock
            password_hash = self.hash_password(new_password)
            
            # Encontrar usuário e atualizar senha
            for user in self.mock_users.values():
                if user.get('id') == user_id:
                    user['password_hash'] = password_hash
                    break
                    
            # Marcar token como usado
            if token in self.mock_reset_tokens:
                self.mock_reset_tokens[token]['used'] = True
                
            return True
            
        try:
            if not self.db_manager or not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
                
            # Criar hash da nova senha
            password_hash = self.hash_password(new_password)
            
            # Atualizar senha do usuário
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (password_hash, user_id)
                )
                
            # Marcar token como usado
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE password_reset_tokens SET used = TRUE WHERE token = %s",
                    (token,)
                )
                
            self.logger.info(f"Senha redefinida com sucesso para o usuário {user_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao redefinir senha: {e}")
            return False
            
    def get_allowed_domains(self) -> List[str]:
        """Retorna a lista de domínios permitidos para registro"""
        return self.ALLOWED_DOMAINS
        
    def get_user_role(self, username: str) -> Optional[str]:
        """Retorna o nível de credencial (role) de um usuário"""
        user = self.get_user_by_username(username)
        return user.get('role') if user else None
        
    def is_admin(self, username: str) -> bool:
        """Verifica se o usuário tem nível de administrador"""
        return self.get_user_role(username) == 'admin'
        
    def is_user(self, username: str) -> bool:
        """Verifica se o usuário tem nível de usuário normal"""
        return self.get_user_role(username) == 'user'
        
    def is_viewer(self, username: str) -> bool:
        """Verifica se o usuário tem nível de visualizador"""
        return self.get_user_role(username) == 'viewer'
        
    def has_permission(self, username: str, required_role: str) -> bool:
        """Verifica se o usuário tem a permissão necessária
        required_role: 'admin', 'user', 'viewer'
        """
        user_role = self.get_user_role(username)
        if not user_role:
            return False
            
        # Hierarquia de permissões: admin > user > viewer
        roles = ['viewer', 'user', 'admin']
        try:
            user_role_index = roles.index(user_role)
            required_role_index = roles.index(required_role)
            return user_role_index >= required_role_index
        except ValueError:
            return False
        
    def send_password_reset_email(self, email: str) -> bool:
        """Envia email de redefinição de senha"""
        # Buscar usuário pelo email
        user = self.get_user_by_email(email)
        if not user:
            # Por segurança, não revelamos se o email existe ou não
            return True
            
        # Verificar se o usuário tem email verificado
        if not user.get('email_verified'):
            # Por segurança, não revelamos se o email existe ou não
            return True
            
        # Gerar token de redefinição
        user_id = user.get('id')
        if not user_id:
            return False
            
        token = self.generate_reset_token(user_id)
        if not token:
            return False
            
        # Enviar email (se email_manager estiver disponível)
        if self.email_manager:
            return self.email_manager.send_password_reset_email(
                email, user['username'], token
            )
        else:
            self.logger.warning("EmailManager não configurado - não é possível enviar email de redefinição")
            return False