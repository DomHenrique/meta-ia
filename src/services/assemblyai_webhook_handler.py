"""
Handler para processar webhooks da AssemblyAI
Este módulo processa os retornos da AssemblyAI quando uma transcrição é concluída
"""

import json
import logging
import hmac
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime
from src.database.db_manager import DatabaseManager
from src.config.settings import Settings


class AssemblyAIWebhookHandler:
    """Handler para processar webhooks da AssemblyAI"""
    
    def __init__(self, db_manager: DatabaseManager, webhook_secret: Optional[str] = None):
        """
        Inicializa o handler de webhook
        
        Args:
            db_manager: Instância do DatabaseManager para salvar dados
            webhook_secret: Secret para autenticação do webhook (opcional)
        """
        self.db_manager = db_manager
        self.webhook_secret = webhook_secret or Settings().ASSEMBLYAI_WEBHOOK_SECRET
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa um webhook recebido da AssemblyAI
        
        Args:
            webhook_data: Dados do webhook da AssemblyAI
        
        Returns:
            Dicionário com resultado do processamento
        """
        self.logger.info("Iniciando processamento de webhook da AssemblyAI")
        self.logger.debug(f"Dados do webhook: {json.dumps(webhook_data, indent=2)[:500]}...")  # Log first 500 chars
        
        try:
            # Estrutura esperada do webhook da AssemblyAI:
            # {
            #   "transcript_id": "...",
            #   "status": "completed" | "error",
            #   "text": "...",  # quando status = completed
            #   "error": "...",  # quando status = error
            #   "words": [...],  # opcional
            #   "confidence": 0.95,  # opcional
            #   "audio_duration": 120.5,  # opcional
            #   ...
            # }
            
            transcript_id = webhook_data.get('transcript_id')
            status = webhook_data.get('status')
            
            if not transcript_id:
                self.logger.error("Webhook sem transcript_id")
                return {
                    'success': False,
                    'error': 'transcript_id não encontrado no webhook'
                }
            
            self.logger.info(f"Processando webhook para transcript_id: {transcript_id}, status: {status}")
            
            # Extrair creative_id dos parâmetros do webhook (se enviado)
            creative_id = webhook_data.get('creative_id') or webhook_data.get('metadata', {}).get('creative_id')
            
            # Se não tiver creative_id no webhook, tentar buscar pelo transcript_id
            if not creative_id:
                self.logger.info(f"Buscando creative_id pelo transcript_id: {transcript_id}")
                creative_id = self._find_creative_by_transcript_id(transcript_id)
            
            if not creative_id:
                self.logger.warning(f"Creative não encontrado para transcript_id: {transcript_id}")
                return {
                    'success': False,
                    'error': f'Creative não encontrado para transcript_id: {transcript_id}'
                }
            
            self.logger.info(f"Creative encontrado: {creative_id} para transcript: {transcript_id}")
            
            # Processar baseado no status
            if status == 'completed':
                self.logger.info(f"Processando transcrição completada para creative {creative_id}")
                return self._process_completed_transcription(webhook_data, creative_id, transcript_id)
            elif status == 'error':
                self.logger.info(f"Processando transcrição com erro para creative {creative_id}")
                return self._process_error_transcription(webhook_data, creative_id, transcript_id)
            else:
                # Status intermediário (queued, processing)
                self.logger.info(f"Processando status intermediário '{status}' para creative {creative_id}")
                return self._process_intermediate_status(webhook_data, creative_id, transcript_id)
        
        except Exception as e:
            self.logger.error(f"Erro ao processar webhook: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _process_completed_transcription(
        self,
        webhook_data: Dict[str, Any],
        creative_id: str,
        transcript_id: str
    ) -> Dict[str, Any]:
        """Processa uma transcrição concluída com sucesso"""
        try:
            self.logger.info(f"Iniciando processamento de transcrição completada para creative {creative_id}")
            
            transcript_text = webhook_data.get('text', '')
            confidence = webhook_data.get('confidence')
            words = webhook_data.get('words', [])
            audio_duration = webhook_data.get('audio_duration')
            
            self.logger.info(f"Transcrição completada recebida, tamanho do texto: {len(transcript_text)} caracteres")
            
            # Atualizar criativo no banco
            self.logger.info(f"Atualizando banco com transcrição completada para creative {creative_id}")
            success = self.db_manager.update_creative_transcription(
                creative_id=creative_id,
                transcript_id=transcript_id,
                transcript_text=transcript_text,
                transcript_status='completed',
                transcript_confidence=confidence
            )
            
            if success:
                self.logger.info(f"Transcrição {transcript_id} salva com sucesso para creative {creative_id}")
                
                # Opcional: salvar palavras com timestamps se disponível
                if words:
                    self.logger.info(f"Salvando {len(words)} palavras com timestamps para creative {creative_id}")
                    self._save_transcript_words(creative_id, words)
                
                return {
                    'success': True,
                    'creative_id': creative_id,
                    'transcript_id': transcript_id,
                    'status': 'completed',
                    'text_length': len(transcript_text),
                    'confidence': confidence,
                    'audio_duration': audio_duration
                }
            else:
                self.logger.error(f"Falha ao atualizar banco para creative {creative_id}")
                return {
                    'success': False,
                    'error': 'Erro ao atualizar banco de dados'
                }
        
        except Exception as e:
            self.logger.error(f"Erro ao processar transcrição concluída: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _process_error_transcription(
        self,
        webhook_data: Dict[str, Any],
        creative_id: str,
        transcript_id: str
    ) -> Dict[str, Any]:
        """Processa uma transcrição com erro"""
        try:
            self.logger.info(f"Iniciando processamento de transcrição com erro para creative {creative_id}")
            
            error_message = webhook_data.get('error', 'Erro desconhecido')
            
            self.logger.error(f"Transcrição {transcript_id} falhou: {error_message}")
            
            # Atualizar criativo com status de erro
            success = self.db_manager.update_creative_transcription(
                creative_id=creative_id,
                transcript_id=transcript_id,
                transcript_text=None,
                transcript_status='error',
                transcript_confidence=None
            )
            
            if success:
                self.logger.info(f"Transcrição {transcript_id} atualizada com status de erro para creative {creative_id}")
                return {
                    'success': True,
                    'creative_id': creative_id,
                    'transcript_id': transcript_id,
                    'status': 'error',
                    'error': error_message
                }
            else:
                self.logger.error(f"Falha ao atualizar banco com erro para creative {creative_id}")
                return {
                    'success': False,
                    'error': 'Erro ao atualizar banco de dados'
                }
        
        except Exception as e:
            self.logger.error(f"Erro ao processar transcrição com erro: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _process_intermediate_status(
        self,
        webhook_data: Dict[str, Any],
        creative_id: str,
        transcript_id: str
    ) -> Dict[str, Any]:
        """Processa status intermediário (queued, processing)"""
        try:
            self.logger.info(f"Iniciando processamento de status intermediário para creative {creative_id}")
            
            status = webhook_data.get('status', 'processing')
            
            self.logger.info(f"Atualizando status intermediário '{status}' para transcrição {transcript_id}")
            
            # Atualizar apenas o status
            success = self.db_manager.update_creative_transcription(
                creative_id=creative_id,
                transcript_id=transcript_id,
                transcript_text=None,
                transcript_status=status,
                transcript_confidence=None
            )
            
            if success:
                self.logger.info(f"Status da transcrição {transcript_id} atualizado para: {status}")
                return {
                    'success': True,
                    'creative_id': creative_id,
                    'transcript_id': transcript_id,
                    'status': status
                }
            else:
                self.logger.error(f"Falha ao atualizar status para creative {creative_id}")
                return {
                    'success': False,
                    'error': 'Erro ao atualizar banco de dados'
                }
        
        except Exception as e:
            self.logger.error(f"Erro ao processar status intermediário: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _find_creative_by_transcript_id(self, transcript_id: str) -> Optional[str]:
        """
        Busca creative_id pelo transcript_id no banco
        
        Args:
            transcript_id: ID da transcrição
        
        Returns:
            creative_id ou None
        """
        try:
            self.logger.info(f"Buscando creative_id pelo transcript_id: {transcript_id}")
            
            if not self.db_manager.connection or self.db_manager.connection.closed:
                self.db_manager.connect()
            
            sql = """
            SELECT creative_id
            FROM creatives
            WHERE transcript_id = %s
            LIMIT 1
            """
            
            with self.db_manager.connection.cursor() as cursor:
                cursor.execute(sql, (transcript_id,))
                result = cursor.fetchone()
                
                if result:
                    creative_id = result['creative_id']
                    self.logger.info(f"Creative encontrado: {creative_id} para transcript_id: {transcript_id}")
                    return creative_id
                else:
                    self.logger.warning(f"Nenhum creative encontrado para transcript_id: {transcript_id}")
            
            return None
        
        except Exception as e:
            self.logger.error(f"Erro ao buscar creative por transcript_id: {e}")
            return None
    
    def _save_transcript_words(self, creative_id: str, words: list):
        """
        Salva palavras com timestamps (opcional - pode ser expandido)
        
        Args:
            creative_id: ID do criativo
            words: Lista de palavras com timestamps
        """
        # Por enquanto apenas log, pode ser expandido para salvar em tabela separada
        self.logger.info(f"Transcrição tem {len(words)} palavras com timestamps para creative {creative_id}")
    
    def verify_webhook_signature(
        self,
        request_body: bytes,
        signature: Optional[str] = None
    ) -> bool:
        """
        Verifica a assinatura do webhook (se configurado)
        
        Args:
            request_body: Corpo da requisição em bytes
            signature: Assinatura do header (opcional)
        
        Returns:
            True se válido ou se não há secret configurado
        """
        if not self.webhook_secret:
            # Se não há secret configurado, aceitar sem verificação
            self.logger.info("Nenhum webhook secret configurado, verificação de assinatura desabilitada")
            return True
        
        if not signature:
            self.logger.warning("Webhook sem assinatura mas secret configurado")
            return False

        try:
            self.logger.info("Verificando assinatura do webhook...")
            
            # Calcular HMAC SHA256
            expected_signature = hmac.new(
                self.webhook_secret.encode('utf-8'),
                request_body,
                hashlib.sha256
            ).hexdigest()
            
            # Comparar assinaturas (timing-safe)
            is_valid = hmac.compare_digest(expected_signature, signature)
            
            if is_valid:
                self.logger.info("Assinatura do webhook verificada com sucesso")
            else:
                self.logger.warning("Assinatura do webhook inválida")
            
            return is_valid
        
        except Exception as e:
            self.logger.error(f"Erro ao verificar assinatura: {e}")
            return False
    
    def handle_webhook_request(
        self,
        request_body: str,
        signature: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processa uma requisição HTTP de webhook (para uso com FastAPI/Flask)
        
        Args:
            request_body: Corpo da requisição HTTP (JSON string ou bytes)
            signature: Assinatura do webhook do header (opcional)
        
        Returns:
            Dicionário com resultado
        """
        try:
            self.logger.info("Recebendo requisição de webhook")
            
            # Converter para bytes se necessário
            if isinstance(request_body, str):
                body_bytes = request_body.encode('utf-8')
                webhook_data = json.loads(request_body)
            else:
                body_bytes = request_body if isinstance(request_body, bytes) else str(request_body).encode('utf-8')
                webhook_data = json.loads(body_bytes.decode('utf-8'))
            
            self.logger.info(f"Requisição de webhook recebida, conteúdo: {len(request_body)} bytes")
            
            # Verificar assinatura se secret estiver configurado
            if self.webhook_secret:
                self.logger.info("Verificando assinatura do webhook...")
                if not self.verify_webhook_signature(body_bytes, signature):
                    self.logger.error("Assinatura do webhook inválida")
                    return {
                        'success': False,
                        'error': 'Assinatura inválida'
                    }
            
            # Processar webhook
            result = self.process_webhook(webhook_data)
            
            if result.get('success'):
                self.logger.info("Webhook processado com sucesso")
            else:
                self.logger.error(f"Erro ao processar webhook: {result.get('error')}")
            
            return result
        
        except json.JSONDecodeError as e:
            self.logger.error(f"Erro ao decodificar JSON do webhook: {e}")
            return {
                'success': False,
                'error': f'JSON inválido: {str(e)}'
            }
        except Exception as e:
            self.logger.error(f"Erro ao processar requisição de webhook: {e}")
            return {
                'success': False,
                'error': str(e)
            }