"""
Módulo para envio de emails
"""

import smtplib
import ssl
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from src.config.settings import Settings
import logging

class EmailManager:
    """Classe para gerenciar o envio de emails"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.setup_logging()
        
    def setup_logging(self):
        """Configura logging"""
        # Verificar se o modo debug está ativado
        debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
        log_level = logging.DEBUG if debug_mode else logging.INFO
        
        logging.basicConfig(level=log_level)
        self.logger = logging.getLogger(__name__)
        self.logger.debug(f"[DEBUG] EmailManager logging configurado com nível: {log_level}")
        
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """
        Envia um email
        
        Args:
            to_email: Email do destinatário
            subject: Assunto do email
            body: Corpo do email (HTML ou texto)
            
        Returns:
            bool: True se o email foi enviado com sucesso, False caso contrário
        """
        self.logger.debug(f"[DEBUG] Iniciando envio de email para: {to_email}")
        self.logger.debug(f"[DEBUG] Assunto: {subject}")
        
        try:
            # Verificar se as configurações de email estão presentes
            self.logger.debug("[DEBUG] Verificando configurações de email")
            self.logger.debug(f"[DEBUG] EMAIL_HOST: {self.settings.EMAIL_HOST}")
            self.logger.debug(f"[DEBUG] EMAIL_PORT: {self.settings.EMAIL_PORT}")
            self.logger.debug(f"[DEBUG] EMAIL_USE_TLS: {self.settings.EMAIL_USE_TLS}")
            self.logger.debug(f"[DEBUG] EMAIL_HOST_USER: {self.settings.EMAIL_HOST_USER}")
            self.logger.debug(f"[DEBUG] EMAIL_FROM: {self.settings.EMAIL_FROM}")
            
            if not all([
                self.settings.EMAIL_HOST,
                self.settings.EMAIL_HOST_USER,
                self.settings.EMAIL_HOST_PASSWORD,
                self.settings.EMAIL_FROM
            ]):
                self.logger.error("Configurações de email incompletas")
                return False
            
            # Criar mensagem
            self.logger.debug("[DEBUG] Criando mensagem de email")
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = self.settings.EMAIL_FROM
            message["To"] = to_email
            
            # Adicionar corpo do email
            self.logger.debug("[DEBUG] Adicionando corpo do email")
            if body.startswith("<html>"):
                # Email HTML
                self.logger.debug("[DEBUG] Formatando email como HTML")
                html_part = MIMEText(body, "html")
                message.attach(html_part)
            else:
                # Email texto simples
                self.logger.debug("[DEBUG] Formatando email como texto simples")
                text_part = MIMEText(body, "plain")
                message.attach(text_part)
            
            # Criar conexão segura
            self.logger.debug("[DEBUG] Criando contexto SSL")
            context = ssl.create_default_context()
            
            # Conectar ao servidor SMTP
            self.logger.debug("[DEBUG] Conectando ao servidor SMTP")
            if self.settings.EMAIL_USE_TLS:
                self.logger.debug("[DEBUG] Usando conexão TLS")
                server = smtplib.SMTP(self.settings.EMAIL_HOST, self.settings.EMAIL_PORT)
                server.starttls(context=context)
                server.login(self.settings.EMAIL_HOST_USER, self.settings.EMAIL_HOST_PASSWORD)
            else:
                self.logger.debug("[DEBUG] Usando conexão SSL")
                server = smtplib.SMTP_SSL(self.settings.EMAIL_HOST, self.settings.EMAIL_PORT, context=context)
                server.login(self.settings.EMAIL_HOST_USER, self.settings.EMAIL_HOST_PASSWORD)
            
            # Enviar email
            self.logger.debug("[DEBUG] Enviando email")
            server.sendmail(self.settings.EMAIL_FROM, to_email, message.as_string())
            server.quit()
            self.logger.debug("[DEBUG] Conexão SMTP encerrada")
            
            self.logger.info(f"Email enviado com sucesso para {to_email}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao enviar email para {to_email}: {e}")
            return False
            
    def send_password_reset_email(self, to_email: str, username: str, reset_token: str) -> bool:
        """
        Envia email de redefinição de senha
        
        Args:
            to_email: Email do destinatário
            username: Nome do usuário
            reset_token: Token de redefinição de senha
            
        Returns:
            bool: True se o email foi enviado com sucesso, False caso contrário
        """
        # Em uma implementação real, você precisaria de uma URL real para a página de redefinição
        reset_url = f"http://localhost:8501/reset-password?token={reset_token}"
        
        subject = "Redefinição de Senha - Meta Ads Analyzer"
        
        # Corpo do email em texto simples
        text_body = f"""
        Olá {username},
        
        Você solicitou a redefinição de sua senha no Meta Ads Analyzer.
        
        Para redefinir sua senha, clique no link abaixo:
        {reset_url}
        
        Este link expirará em 1 hora.
        
        Se você não solicitou esta redefinição, ignore este email.
        
        Atenciosamente,
        Equipe Meta Ads Analyzer
        """
        
        # Corpo do email em HTML
        html_body = f"""
        <html>
          <body>
            <h2>Redefinição de Senha - Meta Ads Analyzer</h2>
            <p>Olá <strong>{username}</strong>,</p>
            <p>Você solicitou a redefinição de sua senha no Meta Ads Analyzer.</p>
            <p>Para redefinir sua senha, clique no botão abaixo:</p>
            <p>
              <a href="{reset_url}" 
                 style="background-color: #007bff; color: white; padding: 10px 20px; 
                        text-decoration: none; border-radius: 5px; display: inline-block;">
                Redefinir Senha
              </a>
            </p>
            <p>Este link expirará em 1 hora.</p>
            <p>Se você não solicitou esta redefinição, ignore este email.</p>
            <br>
            <p>Atenciosamente,<br>Equipe Meta Ads Analyzer</p>
          </body>
        </html>
        """
        
        # Enviar email (prefere HTML se disponível)
        return self.send_email(to_email, subject, html_body)
    
    def send_welcome_email(self, to_email: str, username: str) -> bool:
        """
        Envia email de boas-vindas para novo usuário
        
        Args:
            to_email: Email do destinatário
            username: Nome do usuário
            
        Returns:
            bool: True se o email foi enviado com sucesso, False caso contrário
        """
        subject = "Bem-vindo ao Meta Ads Analyzer!"
        
        # Corpo do email em texto simples
        text_body = f"""
        Olá {username},
        
        Bem-vindo ao Meta Ads Analyzer!
        
        Sua conta foi criada com sucesso e você já pode começar a analisar suas campanhas do Meta Ads.
        
        Com o Meta Ads Analyzer você poderá:
        • Analisar o desempenho de suas campanhas
        • Visualizar métricas detalhadas
        • Identificar oportunidades de otimização
        • Gerar relatórios personalizados
        
        Para começar, faça login em: http://localhost:8501
        
        Se você tiver alguma dúvida ou precisar de ajuda, não hesite em entrar em contato conosco.
        
        Atenciosamente,
        Equipe Meta Ads Analyzer
        """
        
        # Corpo do email em HTML
        html_body = f"""
        <html>
          <body>
            <h2>Bem-vindo ao Meta Ads Analyzer!</h2>
            <p>Olá <strong>{username}</strong>,</p>
            <p>🎉 <strong>Bem-vindo ao Meta Ads Analyzer!</strong></p>
            <p>Sua conta foi criada com sucesso e você já pode começar a analisar suas campanhas do Meta Ads.</p>
            
            <h3>Com o Meta Ads Analyzer você poderá:</h3>
            <ul>
              <li>📊 Analisar o desempenho de suas campanhas</li>
              <li>📈 Visualizar métricas detalhadas</li>
              <li>🎯 Identificar oportunidades de otimização</li>
              <li>📋 Gerar relatórios personalizados</li>
            </ul>
            
            <p>
              <a href="http://localhost:8501" 
                 style="background-color: #28a745; color: white; padding: 12px 25px; 
                        text-decoration: none; border-radius: 5px; display: inline-block;
                        font-weight: bold;">
                🚀 Começar Agora
              </a>
            </p>
            
            <p>Se você tiver alguma dúvida ou precisar de ajuda, não hesite em entrar em contato conosco.</p>
            <br>
            <p>Atenciosamente,<br>Equipe Meta Ads Analyzer</p>
          </body>
        </html>
        """
        
        # Enviar email (prefere HTML se disponível)
        return self.send_email(to_email, subject, html_body)