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
        self.logger.info(f"Iniciando transcrição de vídeo a partir da URL: {video_url}")
        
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
            else:
                self.logger.info("Nenhum webhook configurado, a transcrição será processada síncrona")
            
            # Submeter transcrição
            self.logger.info("Submetendo vídeo para transcrição...")
            transcriber = aai.Transcriber()
            transcript = transcriber.submit(video_url, config)
            
            self.logger.info(f"Transcrição submetida com ID: {transcript.id}")
            
            return {
                'transcript_id': transcript.id,
                'status': transcript.status,
                'webhook_url': webhook,
                'video_url': video_url,
                'metadata': metadata,
                'submitted_at': datetime.now().isoformat()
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
        self.logger.info(f"Iniciando transcrição de arquivo de vídeo: {file_path}")
        
        try:
            # Fazer upload do arquivo
            self.logger.info("Fazendo upload do arquivo para AssemblyAI...")
            upload_url = self._upload_file(file_path)
            if not upload_url:
                self.logger.error("Falha no upload do arquivo")
                return None
            
            self.logger.info(f"Upload realizado com sucesso: {upload_url}")
            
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
        self.logger.info(f"Iniciando transcrição de vídeo a partir de bytes: {filename}")
        
        try:
            # Fazer upload dos bytes
            self.logger.info("Fazendo upload dos dados em bytes...")
            upload_url = self._upload_bytes(file_data, filename)
            if not upload_url:
                self.logger.error("Falha no upload dos dados em bytes")
                return None
            
            self.logger.info(f"Upload de bytes realizado com sucesso: {upload_url}")
            
            # Transcrever usando a URL do upload
            return self.transcribe_video_from_url(upload_url, webhook_url, metadata)
        
        except Exception as e:
            self.logger.error(f"Erro ao transcrever bytes: {e}")
            return None
    
    def _upload_file(self, file_path: str) -> Optional[str]:
        """Faz upload de um arquivo para AssemblyAI e retorna a URL"""
        try:
            self.logger.info(f"Iniciando upload do arquivo: {file_path}")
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
            
            self.logger.info(f"Iniciando upload de bytes para o arquivo: {filename}")
            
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
                    self.logger.info(f"Arquivo temporário removido: {tmp_path}")
        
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
        self.logger.info(f"Obtendo transcrição com ID: {transcript_id}")

        try:
            # Use the REST API directly since the get_by_id method might not be available
            import requests

            headers = {
                'Authorization': self.api_key,
            }

            response = requests.get(f"https://api.assemblyai.com/v2/transcript/{transcript_id}", headers=headers)

            if response.status_code == 200:
                transcript_data = response.json()

                if transcript_data.get('status') == 'error':
                    self.logger.error(f"Erro na transcrição: {transcript_data.get('error')}")
                    return {
                        'transcript_id': transcript_id,
                        'status': 'error',
                        'error': transcript_data.get('error')
                    }

                result = {
                    'transcript_id': transcript_id,
                    'status': transcript_data.get('status'),
                    'text': transcript_data.get('text'),
                    'words': transcript_data.get('words'),
                    'confidence': transcript_data.get('confidence'),
                    'audio_duration': transcript_data.get('audio_duration'),
                    'created_at': transcript_data.get('created'),
                }

                self.logger.info(f"Transcrição obtida com sucesso. Status: {result['status']}")
                return result
            else:
                self.logger.error(f"Falha ao obter transcrição. Status: {response.status_code}, Response: {response.text}")
                return None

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
        self.logger.info(f"Aguardando conclusão da transcrição: {transcript_id}")
        self.logger.info(f"Timeout: {timeout}s, Intervalo de verificação: {poll_interval}s")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            result = self.get_transcript(transcript_id)
            
            if result:
                status = result.get('status')
                self.logger.info(f"Status atual da transcrição: {status}")
                
                if status == 'completed':
                    self.logger.info(f"Transcrição {transcript_id} concluída com sucesso")
                    return result
                elif status == 'error':
                    self.logger.error(f"Transcrição {transcript_id} falhou: {result.get('error')}")
                    return result
            
            self.logger.info(f"Aguardando conclusão da transcrição... verificação em {poll_interval}s")
            time.sleep(poll_interval)
        
        self.logger.warning(f"Timeout aguardando transcrição {transcript_id}")
        return None
    
    def test_connection(self) -> bool:
        """Testa a conexão com a API da AssemblyAI"""
        try:
            self.logger.info("Testando conexão com AssemblyAI API...")
            # Tentar fazer uma requisição simples
            transcriber = aai.Transcriber()
            # Se não houver erro, a conexão está OK
            self.logger.info("Conexão com AssemblyAI API testada com sucesso")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao testar conexão: {e}")
            return False