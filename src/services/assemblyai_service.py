"""
Serviço para transcrição de vídeos usando AssemblyAI
Documentação: https://www.assemblyai.com/docs/deployment/webhooks
"""

import assemblyai as aai
from typing import Optional, Dict, Any
import logging
from datetime import datetime
import requests
import time


class AssemblyAIService:
    """Serviço para transcrever vídeos usando AssemblyAI"""
    
    def __init__(self, api_key: str, webhook_url: Optional[str] = None):
        """
        Inicializa o serviço AssemblyAI
        
        Args:
            api_key: Chave de API da AssemblyAI
            webhook_url: URL do webhook para receber notificações (opcional)
        """
        self.api_key = api_key
        self.webhook_url = webhook_url
        aai.settings.api_key = api_key
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def transcribe_video_from_url(
        self,
        video_url: str,
        webhook_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Transcreve um vídeo a partir de uma URL
        
        Args:
            video_url: URL do vídeo (deve ser acessível publicamente)
            webhook_url: URL do webhook (sobrescreve o padrão se fornecido)
            metadata: Metadados adicionais para associar à transcrição
        
        Returns:
            Dicionário com informações da transcrição ou None em caso de erro
        """
        try:
            # Configurar webhook se fornecido
            webhook = webhook_url or self.webhook_url
            
            # Criar configuração de transcrição
            config = aai.TranscriptionConfig()
            
            if webhook:
                # Adicionar parâmetros de metadados à URL do webhook se fornecidos
                if metadata:
                    from urllib.parse import urlencode
                    params = urlencode(metadata)
                    webhook = f"{webhook}?{params}"
                
                config.webhook_url = webhook
                self.logger.info(f"Webhook configurado: {webhook}")
            
            # Submeter transcrição
            transcriber = aai.Transcriber()
            transcript = transcriber.submit(video_url, config)
            
            self.logger.info(f"Transcrição submetida com ID: {transcript.id}")
            
            return {
                'transcript_id': transcript.id,
                'status': transcript.status,
                'webhook_url': webhook,
                'video_url': video_url,
                'metadata': metadata
            }
        
        except Exception as e:
            self.logger.error(f"Erro ao transcrever vídeo: {e}")
            return None
    
    def transcribe_video_from_file(
        self,
        file_path: str,
        webhook_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Transcreve um vídeo a partir de um arquivo local
        Primeiro faz upload do arquivo, depois submete para transcrição
        
        Args:
            file_path: Caminho do arquivo de vídeo
            webhook_url: URL do webhook (sobrescreve o padrão se fornecido)
            metadata: Metadados adicionais
        
        Returns:
            Dicionário com informações da transcrição ou None em caso de erro
        """
        try:
            # Fazer upload do arquivo
            upload_url = self._upload_file(file_path)
            if not upload_url:
                return None
            
            # Transcrever usando a URL do upload
            return self.transcribe_video_from_url(upload_url, webhook_url, metadata)
        
        except Exception as e:
            self.logger.error(f"Erro ao transcrever arquivo: {e}")
            return None
    
    def transcribe_video_from_bytes(
        self,
        file_data: bytes,
        filename: str,
        webhook_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Transcreve um vídeo a partir de bytes (útil para uploads do Streamlit)
        
        Args:
            file_data: Dados do arquivo em bytes
            filename: Nome do arquivo
            webhook_url: URL do webhook
            metadata: Metadados adicionais
        
        Returns:
            Dicionário com informações da transcrição ou None em caso de erro
        """
        try:
            # Fazer upload dos bytes
            upload_url = self._upload_bytes(file_data, filename)
            if not upload_url:
                return None
            
            # Transcrever usando a URL do upload
            return self.transcribe_video_from_url(upload_url, webhook_url, metadata)
        
        except Exception as e:
            self.logger.error(f"Erro ao transcrever bytes: {e}")
            return None
    
    def _upload_file(self, file_path: str) -> Optional[str]:
        """Faz upload de um arquivo para AssemblyAI e retorna a URL"""
        try:
            transcriber = aai.Transcriber()
            upload_url = transcriber.upload_file(file_path)
            self.logger.info(f"Arquivo enviado com sucesso: {upload_url}")
            return upload_url
        except Exception as e:
            self.logger.error(f"Erro ao fazer upload do arquivo: {e}")
            return None
    
    def _upload_bytes(self, file_data: bytes, filename: str) -> Optional[str]:
        """Faz upload de bytes para AssemblyAI e retorna a URL"""
        try:
            import tempfile
            import os
            
            # Criar arquivo temporário
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as tmp_file:
                tmp_file.write(file_data)
                tmp_path = tmp_file.name
            
            try:
                # Fazer upload
                upload_url = self._upload_file(tmp_path)
                return upload_url
            finally:
                # Remover arquivo temporário
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        
        except Exception as e:
            self.logger.error(f"Erro ao fazer upload de bytes: {e}")
            return None
    
    def get_transcript(self, transcript_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtém o resultado de uma transcrição
        
        Args:
            transcript_id: ID da transcrição
        
        Returns:
            Dicionário com resultado da transcrição ou None
        """
        try:
            transcriber = aai.Transcriber()
            transcript = transcriber.get_by_id(transcript_id)
            
            if transcript.status == aai.TranscriptStatus.error:
                self.logger.error(f"Erro na transcrição: {transcript.error}")
                return {
                    'transcript_id': transcript_id,
                    'status': 'error',
                    'error': transcript.error
                }
            
            return {
                'transcript_id': transcript_id,
                'status': transcript.status.value if hasattr(transcript.status, 'value') else str(transcript.status),
                'text': transcript.text if transcript.text else None,
                'words': [{'text': word.text, 'start': word.start, 'end': word.end} for word in transcript.words] if transcript.words else None,
                'confidence': transcript.confidence if hasattr(transcript, 'confidence') else None,
                'audio_duration': transcript.audio_duration if hasattr(transcript, 'audio_duration') else None,
                'created_at': transcript.created_at.isoformat() if hasattr(transcript, 'created_at') and transcript.created_at else None
            }
        
        except Exception as e:
            self.logger.error(f"Erro ao obter transcrição: {e}")
            return None
    
    def wait_for_transcription(
        self,
        transcript_id: str,
        timeout: int = 300,
        poll_interval: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Aguarda a conclusão de uma transcrição
        
        Args:
            transcript_id: ID da transcrição
            timeout: Tempo máximo de espera em segundos
            poll_interval: Intervalo entre verificações em segundos
        
        Returns:
            Resultado da transcrição ou None se timeout
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            result = self.get_transcript(transcript_id)
            
            if result:
                status = result.get('status')
                
                if status == 'completed':
                    return result
                elif status == 'error':
                    return result
            
            time.sleep(poll_interval)
        
        self.logger.warning(f"Timeout aguardando transcrição {transcript_id}")
        return None
    
    def test_connection(self) -> bool:
        """Testa a conexão com a API da AssemblyAI"""
        try:
            # Tentar fazer uma requisição simples
            transcriber = aai.Transcriber()
            # Se não houver erro, a conexão está OK
            return True
        except Exception as e:
            self.logger.error(f"Erro ao testar conexão: {e}")
            return False

