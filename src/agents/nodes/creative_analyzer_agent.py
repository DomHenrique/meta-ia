"""
Creative Analyzer Agent - Analyzes creative assets including video transcription
"""

import streamlit as st
from typing import Dict, Any, Optional
from langchain_core.messages import AIMessage
from src.agents.states.state import AgentState
from src.services.assemblyai_service import AssemblyAIService
from src.config.settings import Settings
import logging


class CreativeAnalyzerAgent:
    """Agente responsável por analisar ativos criativos, incluindo transcrição de vídeos"""

    def __init__(self, db_manager=None):
        self.name = "creative_analyzer_agent"
        self.db_manager = db_manager
        self.settings = Settings()
        self.setup_logging()
        
        # Inicializar serviço de transcrição se as configurações estiverem disponíveis
        self.assemblyai_service = None
        if hasattr(self.settings, 'ASSEMBLYAI_API_KEY') and self.settings.ASSEMBLYAI_API_KEY:
            try:
                self.assemblyai_service = AssemblyAIService(
                    api_key=self.settings.ASSEMBLYAI_API_KEY,
                    webhook_url=getattr(self.settings, 'ASSEMBLYAI_WEBHOOK_URL', None)
                )
                self.logger.info("Serviço AssemblyAI inicializado com sucesso")
            except Exception as e:
                self.logger.error(f"Erro ao inicializar AssemblyAI service: {e}")

    def setup_logging(self):
        """Configura o logging para o agente"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def run(self, state: AgentState) -> Dict[str, Any]:
        """Analisa ativos criativos, incluindo transcrição de vídeos"""
        self.logger.info("Iniciando análise de criativo")
        
        creative_analysis_request = state.get("creative_analysis_request", {})
        
        # Verificar se há solicitação específica de análise de vídeo
        if creative_analysis_request.get("analyze_video_transcription"):
            return self._analyze_video_transcription(state)
        
        # Analisar criativos do estado
        creatives = state.get("creatives", [])
        if not creatives:
            self.logger.info("Nenhum criativo encontrado para análise")
            return {
                "messages": [
                    AIMessage(
                        content="## Análise de Criativos\n\nNenhum criativo encontrado para análise."
                    )
                ]
            }
        
        analysis_results = []
        
        for creative in creatives:
            self.logger.info(f"Analisando criativo: {creative.get('creative_id', 'unknown')}")
            
            # Verificar se é um vídeo e se precisa de transcrição
            if creative.get('media_type') == 'video':
                analysis = self._analyze_video_creative(creative, state)
                analysis_results.append(analysis)
            else:
                analysis = self._analyze_non_video_creative(creative)
                analysis_results.append(analysis)
        
        # Gerar mensagem de resposta
        analysis_message = self._generate_analysis_message(analysis_results)
        
        return {
            "messages": [
                AIMessage(
                    content=analysis_message
                )
            ]
        }

    def _analyze_video_creative(self, creative: Dict[str, Any], state: AgentState) -> Dict[str, Any]:
        """Analisa um criativo de vídeo, incluindo transcrição se necessário"""
        self.logger.info(f"Iniciando análise de criativo de vídeo: {creative.get('creative_id', 'unknown')}")
        
        analysis = {
            "creative_id": creative.get('creative_id'),
            "media_type": "video",
            "analysis": {},
            "transcription": None
        }
        
        # Verificar se já existe transcrição no estado ou banco de dados
        existing_transcription = self._get_existing_transcription(creative)
        if existing_transcription:
            self.logger.info(f"Transcrição existente encontrada para creative {creative.get('creative_id')}")
            analysis["transcription"] = existing_transcription
        else:
            # Verificar se temos a URL do vídeo ou outro identificador para transcrever
            video_url = creative.get('video_url') or creative.get('asset_url')
            if video_url and self.assemblyai_service:
                self.logger.info(f"Solicitando transcrição para vídeo: {video_url}")
                
                # Iniciar processo de transcrição
                transcription_result = self._transcribe_video(
                    video_url=video_url,
                    creative_id=creative.get('creative_id')
                )
                
                if transcription_result:
                    analysis["transcription"] = transcription_result
                    self.logger.info(f"Transcrição iniciada para creative {creative.get('creative_id')}")
                else:
                    self.logger.warning(f"Falha ao iniciar transcrição para creative {creative.get('creative_id')}")
                    analysis["transcription"] = {
                        "status": "failed",
                        "error": "Não foi possível iniciar a transcrição"
                    }
            else:
                self.logger.info(f"Nenhuma URL de vídeo disponível para transcrição")
                analysis["transcription"] = {
                    "status": "not_available",
                    "error": "URL do vídeo não disponível"
                }
        
        # Análise adicional do vídeo
        analysis["analysis"] = self._analyze_video_content(creative, analysis["transcription"])
        
        return analysis

    def _analyze_non_video_creative(self, creative: Dict[str, Any]) -> Dict[str, Any]:
        """Analisa criativo que não é vídeo"""
        self.logger.info(f"Analisando criativo não-vídeo: {creative.get('creative_id', 'unknown')}")
        
        analysis = {
            "creative_id": creative.get('creative_id'),
            "media_type": creative.get('media_type', 'unknown'),
            "analysis": {},
            "transcription": None
        }
        
        # Para não-vídeos, apenas fazemos análise básica
        analysis["analysis"] = self._analyze_non_video_content(creative)
        
        return analysis

    def _get_existing_transcription(self, creative: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Obtém transcrição existente do banco de dados ou estado"""
        try:
            self.logger.info(f"Verificando transcrição existente para creative {creative.get('creative_id')}")
            
            # Tentar obter do banco de dados
            if self.db_manager and creative.get('creative_id'):
                creative_from_db = self.db_manager.get_creative(creative['creative_id'])
                if creative_from_db and creative_from_db.get('transcript_text'):
                    self.logger.info(f"Transcrição encontrada no banco de dados para creative {creative['creative_id']}")
                    return {
                        "text": creative_from_db.get('transcript_text'),
                        "status": creative_from_db.get('transcript_status', 'completed'),
                        "confidence": creative_from_db.get('transcript_confidence'),
                        "transcript_id": creative_from_db.get('transcript_id')
                    }
            
            # Verificar no estado atual
            existing_transcriptions = creative.get('transcriptions', {})
            transcript_id = creative.get('transcript_id')
            
            if transcript_id and transcript_id in existing_transcriptions:
                self.logger.info(f"Transcrição encontrada no estado para creative {creative['creative_id']}")
                return existing_transcriptions[transcript_id]
            
            return None
        
        except Exception as e:
            self.logger.error(f"Erro ao obter transcrição existente: {e}")
            return None

    def _transcribe_video(self, video_url: str, creative_id: str) -> Optional[Dict[str, Any]]:
        """Inicia o processo de transcrição de vídeo"""
        self.logger.info(f"Iniciando transcrição de vídeo para creative {creative_id} e URL {video_url}")
        
        try:
            if not self.assemblyai_service:
                self.logger.error("Serviço AssemblyAI não está inicializado")
                return None
            
            # Submeter vídeo para transcrição
            result = self.assemblyai_service.transcribe_video_from_url(
                video_url=video_url,
                metadata={"creative_id": creative_id}
            )
            
            if result:
                self.logger.info(f"Transcrição submetida com sucesso para creative {creative_id}")
                
                # Salvar informações da transcrição no banco de dados
                if self.db_manager:
                    self.db_manager.update_creative_transcription(
                        creative_id=creative_id,
                        transcript_id=result['transcript_id'],
                        transcript_status='processing',
                        transcript_text=None,
                        transcript_confidence=None
                    )
                    self.logger.info(f"Status da transcrição salvo no banco para creative {creative_id}")
                
                return result
            else:
                self.logger.error(f"Falha ao submeter transcrição para creative {creative_id}")
                return None
        
        except Exception as e:
            self.logger.error(f"Erro ao transcrever vídeo: {e}")
            return None

    def _analyze_video_content(self, creative: Dict[str, Any], transcription: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Analisa conteúdo de vídeo com base na transcrição"""
        self.logger.info(f"Analisando conteúdo de vídeo para creative {creative.get('creative_id')}")
        
        analysis = {
            "has_transcription": transcription is not None,
            "transcription_status": transcription.get('status', 'not_available') if transcription else 'not_available',
            "key_elements": [],
            "sentiment": "neutral",
            "duration_analysis": None
        }
        
        if transcription and transcription.get('text'):
            text = transcription['text']
            self.logger.info(f"Analisando transcrição com {len(text)} caracteres")
            
            # Análise básica do texto transcrito
            analysis["key_elements"] = self._extract_key_elements_from_transcription(text)
            analysis["word_count"] = len(text.split())
            analysis["character_count"] = len(text)
            
            # Análise de sentimento (simplificada)
            analysis["sentiment"] = self._analyze_sentiment(text)
            
        else:
            self.logger.info(f"Nenhuma transcrição disponível para análise de conteúdo")
        
        return analysis

    def _analyze_non_video_content(self, creative: Dict[str, Any]) -> Dict[str, Any]:
        """Analisa conteúdo que não é vídeo"""
        self.logger.info(f"Analisando conteúdo não-vídeo para creative {creative.get('creative_id')}")
        
        analysis = {
            "has_transcription": False,
            "transcription_status": "not_applicable",
            "key_elements": [],
            "description": f"Criativo do tipo {creative.get('media_type', 'unknown')}"
        }
        
        return analysis

    def _extract_key_elements_from_transcription(self, text: str) -> list:
        """Extrai elementos-chave da transcrição"""
        self.logger.info(f"Extraindo elementos-chave da transcrição com {len(text)} caracteres")
        
        # Palavras-chave que indicam ações, benefícios, urgência, etc.
        key_elements = []
        
        # Verificar ações
        action_keywords = ["compre", "clique", "agora", "hoje", "comprar", "vá", "ligue", "visite", "experimente"]
        for keyword in action_keywords:
            if keyword.lower() in text.lower():
                key_elements.append(f"Ação: {keyword}")
        
        # Verificar benefícios
        benefit_keywords = ["grátis", "desconto", "promoção", "vantagem", "benefício", "oportunidade"]
        for keyword in benefit_keywords:
            if keyword.lower() in text.lower():
                key_elements.append(f"Benefício: {keyword}")
        
        # Verificar emoções
        emotion_keywords = ["incrível", "fantástico", "maravilhoso", "melhor", "excelente", "surpreendente"]
        for keyword in emotion_keywords:
            if keyword.lower() in text.lower():
                key_elements.append(f"Emoção: {keyword}")
        
        self.logger.info(f"Encontrados {len(key_elements)} elementos-chave na transcrição")
        return key_elements

    def _analyze_sentiment(self, text: str) -> str:
        """Análise de sentimento simplificada"""
        self.logger.info("Analisando sentimento da transcrição")
        
        positive_words = ["bom", "ótimo", "excelente", "incrível", "fantástico", "maravilhoso", "ótima", "sucesso", "melhor", "adorei"]
        negative_words = ["ruim", "péssimo", "horrível", "detestei", "não", "nunca", "pior", "errei", "erro", "problema"]
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            sentiment = "positive"
        elif negative_count > positive_count:
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        self.logger.info(f"Sentimento analisado: {sentiment} (positivo: {positive_count}, negativo: {negative_count})")
        return sentiment

    def _generate_analysis_message(self, analysis_results: list) -> str:
        """Gera mensagem de análise formatada"""
        self.logger.info(f"Gerando mensagem de análise para {len(analysis_results)} criativos")
        
        message_parts = ["## Análise de Criativos", ""]
        
        for i, analysis in enumerate(analysis_results, 1):
            message_parts.append(f"### Criativo {i}")
            message_parts.append(f"- **ID:** {analysis['creative_id']}")
            message_parts.append(f"- **Tipo:** {analysis['media_type']}")
            
            if analysis['media_type'] == 'video':
                transcription = analysis.get('transcription')
                if transcription:
                    status = transcription.get('status', 'unknown')
                    message_parts.append(f"- **Transcrição:** {status}")
                    
                    if status == 'completed' and transcription.get('text'):
                        # Adicionar primeiros 200 caracteres da transcrição
                        text_preview = transcription['text'][:200] + "..." if len(transcription['text']) > 200 else transcription['text']
                        message_parts.append(f"- **Transcrição (prévia):** {text_preview}")
                    
                    analysis_data = analysis.get('analysis', {})
                    if analysis_data.get('word_count'):
                        message_parts.append(f"- **Palavras:** {analysis_data['word_count']}")
                    
                    key_elements = analysis_data.get('key_elements', [])
                    if key_elements:
                        message_parts.append(f"- **Elementos-chave:** {', '.join(key_elements)}")
                
                message_parts.append("")
            else:
                message_parts.append(f"- Análise básica completada")
                message_parts.append("")
        
        full_message = "\n".join(message_parts)
        self.logger.info("Mensagem de análise gerada com sucesso")
        return full_message

    def _analyze_video_transcription(self, state: AgentState) -> Dict[str, Any]:
        """Analisa especificamente a transcrição de vídeo solicitada"""
        self.logger.info("Iniciando análise específica de transcrição de vídeo")
        
        creative_analysis_request = state.get("creative_analysis_request", {})
        video_url = creative_analysis_request.get("video_url")
        creative_id = creative_analysis_request.get("creative_id")
        
        if not video_url:
            self.logger.error("Nenhuma URL de vídeo fornecida para análise")
            return {
                "messages": [
                    AIMessage(
                        content="## Análise de Vídeo\n\nNenhuma URL de vídeo fornecida para análise."
                    )
                ]
            }
        
        # Iniciar transcrição
        transcription_result = self._transcribe_video(video_url, creative_id)
        
        if transcription_result:
            # Aguardar conclusão da transcrição (em um cenário real, isso seria assíncrono)
            if transcription_result.get('webhook_url'):
                # Com webhook, retornar mensagem de status
                message = f"""
## Transcrição de Vídeo Iniciada

- **Video URL:** {video_url}
- **Transcript ID:** {transcription_result['transcript_id']}
- **Status:** {transcription_result['status']}
- **Aguardando webhook para atualização...**
                """
            else:
                # Sem webhook, tentar obter resultado síncrono
                from src.services.assemblyai_service import AssemblyAIService
                sync_service = AssemblyAIService(api_key=self.settings.ASSEMBLYAI_API_KEY)
                
                self.logger.info("Aguardando conclusão da transcrição...")
                final_result = sync_service.wait_for_transcription(transcription_result['transcript_id'])
                
                if final_result and final_result.get('status') == 'completed':
                    message = f"""
## Transcrição de Vídeo Concluída

- **Video URL:** {video_url}
- **Transcript ID:** {transcription_result['transcript_id']}
- **Status:** {final_result['status']}
- **Confiança:** {final_result.get('confidence', 'N/A')}
- **Duração:** {final_result.get('audio_duration', 'N/A')} segundos

**Transcrição:**
{final_result.get('text', 'Nenhuma transcrição encontrada')[:1000]}...
                    """
                elif final_result and final_result.get('status') == 'error':
                    message = f"""
## Erro na Transcrição de Vídeo

- **Video URL:** {video_url}
- **Transcript ID:** {transcription_result['transcript_id']}
- **Erro:** {final_result.get('error', 'Erro desconhecido')}
                    """
                else:
                    message = f"""
## Transcrição de Vídeo

- **Video URL:** {video_url}
- **Transcript ID:** {transcription_result['transcript_id']}
- **Status:** {transcription_result['status']}

Aguardando conclusão da transcrição...
                    """
        else:
            message = f"""
## Falha na Transcrição de Vídeo

Não foi possível iniciar a transcrição para o vídeo: {video_url}
            """
        
        return {
            "messages": [
                AIMessage(
                    content=message
                )
            ]
        }