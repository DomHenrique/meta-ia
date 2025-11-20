"""
Serviço para retry automático de transcrições falhadas
"""

import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
from src.database.db_manager import DatabaseManager
from src.services.assemblyai_service import AssemblyAIService
from src.config.settings import Settings


class AssemblyAIRetryService:
    """Serviço para reprocessar transcrições falhadas"""
    
    def __init__(
        self,
        db_manager: DatabaseManager,
        assemblyai_service: AssemblyAIService,
        max_retries: int = 3
    ):
        """
        Inicializa o serviço de retry
        
        Args:
            db_manager: Instância do DatabaseManager
            assemblyai_service: Instância do AssemblyAIService
            max_retries: Número máximo de tentativas
        """
        self.db_manager = db_manager
        self.assemblyai_service = assemblyai_service
        self.max_retries = max_retries
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def retry_failed_transcriptions(self) -> Dict[str, Any]:
        """
        Reprocessa transcrições que falharam
        
        Returns:
            Dicionário com estatísticas do retry
        """
        try:
            # Buscar criativos falhados
            failed_creatives = self.db_manager.get_failed_creatives(max_retries=self.max_retries)
            
            if not failed_creatives:
                return {
                    'success': True,
                    'processed': 0,
                    'message': 'Nenhum criativo falhado encontrado para reprocessar'
                }
            
            self.logger.info(f"Encontrados {len(failed_creatives)} criativos falhados para reprocessar")
            
            results = {
                'success': 0,
                'failed': 0,
                'skipped': 0,
                'details': []
            }
            
            for creative in failed_creatives:
                try:
                    # Verificar se é vídeo com transcript_id
                    if creative['media_type'] != 'video' or not creative.get('transcript_id'):
                        results['skipped'] += 1
                        continue
                    
                    # Tentar obter transcrição novamente
                    transcript_result = self.assemblyai_service.get_transcript(
                        creative['transcript_id']
                    )
                    
                    if transcript_result:
                        status = transcript_result.get('status')
                        
                        if status == 'completed':
                            # Atualizar no banco
                            self.db_manager.update_creative_transcription(
                                creative_id=creative['creative_id'],
                                transcript_id=creative['transcript_id'],
                                transcript_text=transcript_result.get('text'),
                                transcript_status='completed',
                                transcript_confidence=transcript_result.get('confidence')
                            )
                            
                            # Resetar retry count
                            self.db_manager.update_creative_retry(
                                creative_id=creative['creative_id'],
                                retry_count=0,
                                error_message=None
                            )
                            
                            results['success'] += 1
                            results['details'].append({
                                'creative_id': creative['creative_id'],
                                'status': 'success',
                                'message': 'Transcrição recuperada com sucesso'
                            })
                        
                        elif status == 'error':
                            # Incrementar retry count
                            new_retry_count = creative['retry_count'] + 1
                            error_msg = transcript_result.get('error', 'Erro desconhecido')
                            
                            self.db_manager.update_creative_retry(
                                creative_id=creative['creative_id'],
                                retry_count=new_retry_count,
                                error_message=error_msg
                            )
                            
                            if new_retry_count >= self.max_retries:
                                results['failed'] += 1
                                results['details'].append({
                                    'creative_id': creative['creative_id'],
                                    'status': 'failed',
                                    'message': f'Máximo de tentativas atingido: {error_msg}'
                                })
                            else:
                                results['skipped'] += 1
                                results['details'].append({
                                    'creative_id': creative['creative_id'],
                                    'status': 'retrying',
                                    'message': f'Tentativa {new_retry_count}/{self.max_retries}: {error_msg}'
                                })
                        
                        else:
                            # Status intermediário, aguardar
                            results['skipped'] += 1
                    
                    else:
                        # Não foi possível obter transcrição
                        new_retry_count = creative['retry_count'] + 1
                        self.db_manager.update_creative_retry(
                            creative_id=creative['creative_id'],
                            retry_count=new_retry_count,
                            error_message='Não foi possível obter status da transcrição'
                        )
                        
                        if new_retry_count >= self.max_retries:
                            results['failed'] += 1
                        else:
                            results['skipped'] += 1
                
                except Exception as e:
                    self.logger.error(f"Erro ao reprocessar creative {creative['creative_id']}: {e}")
                    results['failed'] += 1
                    results['details'].append({
                        'creative_id': creative['creative_id'],
                        'status': 'error',
                        'message': str(e)
                    })
            
            return {
                'success': True,
                'processed': len(failed_creatives),
                'results': results
            }
        
        except Exception as e:
            self.logger.error(f"Erro ao reprocessar transcrições: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def retry_specific_creative(self, creative_id: str) -> Dict[str, Any]:
        """
        Reprocessa um criativo específico
        
        Args:
            creative_id: ID do criativo
        
        Returns:
            Resultado do retry
        """
        try:
            creative = self.db_manager.get_creative(creative_id)
            
            if not creative:
                return {
                    'success': False,
                    'error': 'Criativo não encontrado'
                }
            
            if creative['media_type'] != 'video':
                return {
                    'success': False,
                    'error': 'Apenas vídeos podem ser reprocessados'
                }
            
            if not creative.get('transcript_id'):
                return {
                    'success': False,
                    'error': 'Nenhuma transcrição iniciada para este criativo'
                }
            
            # Obter status atual
            transcript_result = self.assemblyai_service.get_transcript(
                creative['transcript_id']
            )
            
            if transcript_result and transcript_result.get('status') == 'completed':
                # Atualizar no banco
                self.db_manager.update_creative_transcription(
                    creative_id=creative_id,
                    transcript_id=creative['transcript_id'],
                    transcript_text=transcript_result.get('text'),
                    transcript_status='completed',
                    transcript_confidence=transcript_result.get('confidence')
                )
                
                return {
                    'success': True,
                    'message': 'Transcrição recuperada com sucesso',
                    'text_length': len(transcript_result.get('text', ''))
                }
            else:
                return {
                    'success': False,
                    'error': transcript_result.get('error', 'Transcrição ainda não concluída')
                }
        
        except Exception as e:
            self.logger.error(f"Erro ao reprocessar criativo {creative_id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }

