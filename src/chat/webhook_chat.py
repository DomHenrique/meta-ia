"""
Sistema de chat integrado via webhook para n8n
"""

import requests
import json
from typing import Optional, Dict, Any
import logging
import time

class WebhookChat:
    """Cliente para integração de chat via webhook"""
    
    def __init__(self, webhook_url: Optional[str]):
        self.webhook_url = webhook_url
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def send_message(self, message: str, context: Dict[str, Any] = None) -> Optional[str]:
        """Envia mensagem via webhook e retorna resposta"""
        if not self.webhook_url:
            return "❌ Webhook não configurado. Configure a URL do webhook nas configurações."
        
        try:
            payload = {
                "message": message,
                "timestamp": time.time(),
                "context": context or {},
                "source": "meta_ads_analyzer"
            }
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            response.raise_for_status()
            
            # Processar resposta
            if response.headers.get('content-type', '').startswith('application/json'):
                response_data = response.json()
                return response_data.get('response', response_data.get('message', 'Resposta recebida'))
            else:
                return response.text
        
        except requests.exceptions.Timeout:
            return "⏱️ Timeout na resposta do webhook. Tente novamente."
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro na requisição webhook: {e}")
            return f"❌ Erro na comunicação: {str(e)}"
        
        except Exception as e:
            self.logger.error(f"Erro inesperado no webhook: {e}")
            return "❌ Erro inesperado. Tente novamente."
    
    def test_webhook(self) -> bool:
        """Testa conectividade do webhook"""
        if not self.webhook_url:
            return False
        
        try:
            test_payload = {
                "test": True,
                "message": "Teste de conectividade",
                "timestamp": time.time()
            }
            
            response = requests.post(
                self.webhook_url,
                json=test_payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            return response.status_code == 200
        
        except Exception as e:
            self.logger.error(f"Erro no teste de webhook: {e}")
            return False
    
    def send_campaign_context(self, message: str, campaign_data: Dict[str, Any]) -> Optional[str]:
        """Envia mensagem com contexto de campanha específica"""
        context = {
            "type": "campaign_analysis",
            "campaign_data": campaign_data
        }
        
        return self.send_message(message, context)
    
    def send_metrics_context(self, message: str, metrics_data: Dict[str, Any]) -> Optional[str]:
        """Envia mensagem com contexto de métricas"""
        context = {
            "type": "metrics_analysis",
            "metrics_data": metrics_data
        }
        
        return self.send_message(message, context)
