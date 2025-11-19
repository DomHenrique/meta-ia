"""
Gerenciador de armazenamento MinIO (S3-compatible)
"""

import io
import re
from typing import Optional, List, Dict, Any
import urllib.parse
from datetime import datetime, timedelta
import logging
from minio import Minio
from minio.error import S3Error
from minio.commonconfig import Tags
from urllib3.response import HTTPResponse

class MinIOStorage:
    """Classe para gerenciar armazenamento de arquivos no MinIO"""
    
    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        secure: bool = False,
        region: Optional[str] = None,
        bucket_name: str = "meta-ads-analyzer"
    ):
        """
        Inicializa cliente MinIO
        
        Args:
            endpoint: Endpoint do servidor MinIO (ex: localhost:9000)
            access_key: Chave de acesso
            secret_key: Chave secreta
            secure: Usar HTTPS (True) ou HTTP (False)
            region: Região (opcional)
            bucket_name: Nome do bucket padrão
        """
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.secure = secure
        self.region = region
        self.bucket_name = bucket_name
        
        self.setup_logging()
        
        # Inicializar cliente MinIO
        try:
            self.client = Minio(
                endpoint,
                access_key=access_key,
                secret_key=secret_key,
                secure=secure,
                region=region
            )
            self.logger.info(f"Cliente MinIO inicializado: {endpoint}")
        except Exception as e:
            self.logger.error(f"Erro ao inicializar cliente MinIO: {e}")
            raise
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def _clean_metadata_value(self, value: str) -> str:
        """
        Limpa valor de metadado para conter apenas caracteres ASCII

        Args:
            value: Valor de metadado a ser limpo

        Returns:
            Valor de metadado com caracteres ASCII apenas
        """
        # Ensure we return an ASCII-only string suitable for S3/MinIO metadata.
        # Instead of removing non-ASCII characters (which loses information),
        # percent-encode the value so it's ASCII-safe and reversible by the caller
        # if needed (urllib.parse.unquote).
        if not isinstance(value, str):
            value = str(value)

        # Strip control characters that could break headers
        value = value.replace('\n', '').replace('\r', '').replace('\t', '')

        # If already pure US-ASCII printable, return as-is
        if re.match(r'^[\x20-\x7E]*$', value):
            return value

        # Percent-encode everything (including spaces) to ensure ASCII-only
        return urllib.parse.quote(value, safe='')
    
    def test_connection(self) -> bool:
        """Testa conexão com MinIO"""
        try:
            # Listar buckets para testar conexão
            buckets = self.client.list_buckets()
            self.logger.info("Conexão com MinIO estabelecida com sucesso")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao testar conexão com MinIO: {e}")
            return False
    
    def create_bucket(self, bucket_name: Optional[str] = None, location: Optional[str] = None) -> bool:
        """
        Cria um bucket no MinIO
        
        Args:
            bucket_name: Nome do bucket (usa o padrão se None)
            location: Localização do bucket (opcional)
        
        Returns:
            True se criado com sucesso, False caso contrário
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            # Verificar se bucket já existe
            if self.client.bucket_exists(bucket_name):
                self.logger.info(f"Bucket '{bucket_name}' já existe")
                return True
            
            # Criar bucket
            self.client.make_bucket(bucket_name, location=location)
            self.logger.info(f"Bucket '{bucket_name}' criado com sucesso")
            return True
            
        except S3Error as e:
            self.logger.error(f"Erro ao criar bucket '{bucket_name}': {e}")
            return False
        except Exception as e:
            self.logger.error(f"Erro inesperado ao criar bucket: {e}")
            return False
    
    def list_buckets(self) -> List[str]:
        """Lista todos os buckets"""
        try:
            buckets = self.client.list_buckets()
            return [bucket.name for bucket in buckets]
        except Exception as e:
            self.logger.error(f"Erro ao listar buckets: {e}")
            return []
    
    def upload_file(
        self,
        file_data: bytes,
        object_name: str,
        bucket_name: Optional[str] = None,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        folder: Optional[str] = None
    ) -> bool:
        """
        Faz upload de um arquivo para o MinIO
        
        Args:
            file_data: Dados do arquivo em bytes
            object_name: Nome do objeto no bucket
            bucket_name: Nome do bucket (usa o padrão se None)
            content_type: Tipo MIME do arquivo
            metadata: Metadados adicionais
            folder: Pasta dentro do bucket (ex: "uploads/2024/01/")
        
        Returns:
            True se upload bem-sucedido, False caso contrário
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        # Garantir que o bucket existe
        if not self.create_bucket(bucket_name):
            return False
        
        try:
            # Use o nome do objeto tal como fornecido. S3/MinIO suportam nomes
            # UTF-8 para objetos; evitamos modificar o nome do arquivo para
            # preservar caracteres e tornar o comportamento previsível.
            if folder:
                # Remover barra inicial/terminal se existir
                folder = folder.strip('/')
                if folder:
                    object_path = f"{folder}/{object_name}"
                else:
                    object_path = object_name
            else:
                object_path = object_name
            
            # Criar objeto de dados
            data = io.BytesIO(file_data)
            length = len(file_data)
            
            # Limpar metadados para garantir que contenham apenas caracteres ASCII
            if metadata:
                cleaned_metadata = {}
                for key, value in metadata.items():
                    cleaned_key = self._clean_metadata_value(key)
                    cleaned_value = self._clean_metadata_value(value)
                    cleaned_metadata[cleaned_key] = cleaned_value
                metadata = cleaned_metadata

            # Fazer upload
            result = self.client.put_object(
                bucket_name,
                object_path,
                data,
                length,
                content_type=content_type,
                metadata=metadata
            )
            
            self.logger.info(f"Arquivo '{object_path}' enviado com sucesso para bucket '{bucket_name}'")
            return True
            
        except S3Error as e:
            self.logger.error(f"Erro ao fazer upload do arquivo: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Erro inesperado ao fazer upload: {e}")
            return False
    
    def download_file(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
        folder: Optional[str] = None
    ) -> Optional[bytes]:
        """
        Faz download de um arquivo do MinIO
        
        Args:
            object_name: Nome do objeto
            bucket_name: Nome do bucket
            folder: Pasta dentro do bucket
        
        Returns:
            Dados do arquivo em bytes ou None se erro
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            # Construir caminho completo
            if folder:
                folder = folder.strip('/')
                if folder:
                    object_path = f"{folder}/{object_name}"
                else:
                    object_path = object_name
            else:
                object_path = object_name
            
            # Fazer download
            response: HTTPResponse = self.client.get_object(bucket_name, object_path)
            data = response.read()
            response.close()
            response.release_conn()
            
            return data
            
        except S3Error as e:
            self.logger.error(f"Erro ao fazer download do arquivo: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Erro inesperado ao fazer download: {e}")
            return None
    
    def list_files(
        self,
        bucket_name: Optional[str] = None,
        folder: Optional[str] = None,
        recursive: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Lista arquivos em um bucket/pasta
        
        Args:
            bucket_name: Nome do bucket
            folder: Pasta dentro do bucket
            recursive: Listar recursivamente
        
        Returns:
            Lista de dicionários com informações dos arquivos
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            prefix = folder.strip('/') + '/' if folder else ''
            
            objects = self.client.list_objects(
                bucket_name,
                prefix=prefix,
                recursive=recursive
            )
            
            files = []
            for obj in objects:
                files.append({
                    'name': obj.object_name,
                    'size': obj.size,
                    'last_modified': obj.last_modified,
                    'etag': obj.etag,
                    'content_type': obj.content_type
                })
            
            return files
            
        except Exception as e:
            self.logger.error(f"Erro ao listar arquivos: {e}")
            return []
    
    def delete_file(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
        folder: Optional[str] = None
    ) -> bool:
        """
        Deleta um arquivo do MinIO
        
        Args:
            object_name: Nome do objeto
            bucket_name: Nome do bucket
            folder: Pasta dentro do bucket
        
        Returns:
            True se deletado com sucesso, False caso contrário
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            # Construir caminho completo
            if folder:
                folder = folder.strip('/')
                if folder:
                    object_path = f"{folder}/{object_name}"
                else:
                    object_path = object_name
            else:
                object_path = object_name
            
            self.client.remove_object(bucket_name, object_path)
            self.logger.info(f"Arquivo '{object_path}' deletado com sucesso")
            return True
            
        except S3Error as e:
            self.logger.error(f"Erro ao deletar arquivo: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Erro inesperado ao deletar arquivo: {e}")
            return False
    
    def create_folder_structure(self, folder_path: str, bucket_name: Optional[str] = None) -> bool:
        """
        Cria estrutura de pastas no bucket (usando arquivo vazio como marcador)
        
        Args:
            folder_path: Caminho da pasta (ex: "uploads/2024/01/")
            bucket_name: Nome do bucket
        
        Returns:
            True se criado com sucesso
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            # Garantir que o bucket existe
            if not self.create_bucket(bucket_name):
                return False
            
            # Criar arquivo marcador para a pasta
            folder_path = folder_path.strip('/')
            if not folder_path.endswith('/'):
                folder_path += '/'
            
            marker_name = f"{folder_path}.keep"
            self.upload_file(
                b"",
                marker_name,
                bucket_name=bucket_name,
                content_type="text/plain"
            )
            
            self.logger.info(f"Estrutura de pasta '{folder_path}' criada")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao criar estrutura de pasta: {e}")
            return False
    
    def get_presigned_url(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
        folder: Optional[str] = None,
        expires: timedelta = timedelta(hours=1)
    ) -> Optional[str]:
        """
        Gera URL pré-assinada para acesso temporário ao arquivo
        
        Args:
            object_name: Nome do objeto
            bucket_name: Nome do bucket
            folder: Pasta dentro do bucket
            expires: Tempo de expiração da URL
        
        Returns:
            URL pré-assinada ou None se erro
        """
        if not bucket_name:
            bucket_name = self.bucket_name
        
        try:
            # Construir caminho completo
            if folder:
                folder = folder.strip('/')
                if folder:
                    object_path = f"{folder}/{object_name}"
                else:
                    object_path = object_name
            else:
                object_path = object_name
            
            url = self.client.presigned_get_object(
                bucket_name,
                object_path,
                expires=expires
            )
            
            return url
            
        except Exception as e:
            self.logger.error(f"Erro ao gerar URL pré-assinada: {e}")
            return None


