"""
Creative Analyzer Agent - Analisa imagens e criativos usando LangGraph
"""

from typing import Dict, Any
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END
from src.agents.states.state import AgentState
from src.config.settings import Settings
import base64
import logging


class CreativeAnalyzerAgent:
    """Agente especializado em analisar imagens e criativos"""
    
    def __init__(self):
        self.name = "creative_analyzer_agent"
        self.settings = Settings()
        self.setup_logging()
        
        # Inicializar LLM se OpenAI estiver configurado
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o",  # GPT-4o tem suporte a visão
                temperature=0.2
            )
        else:
            self.llm = None
            self.logger.warning("OpenAI API Key não configurado - Análise de imagens não funcionará")
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Analisa uma imagem ou criativo"""
        creative_data = state.get("creative_data", {})
        image_url = creative_data.get("image_url")
        image_bytes = creative_data.get("image_bytes")
        image_base64 = creative_data.get("image_base64")
        
        if not image_url and not image_bytes and not image_base64:
            return {
                "messages": [
                    AIMessage(content="❌ Nenhuma imagem fornecida para análise.")
                ],
                "next_agent": END
            }
        
        if not self.llm:
            return {
                "messages": [
                    AIMessage(content="❌ OpenAI API Key não configurado. Não é possível analisar imagens.")
                ],
                "next_agent": END
            }
        
        try:
            # Preparar imagem para análise
            if image_base64:
                image_data = image_base64
            elif image_bytes:
                image_data = base64.b64encode(image_bytes).decode('utf-8')
            else:
                # Se for URL, precisamos baixar a imagem
                import requests
                response = requests.get(image_url)
                image_bytes = response.content
                image_data = base64.b64encode(image_bytes).decode('utf-8')
            
            # Criar prompt para análise
            analysis = self._analyze_image(image_data, creative_data.get("context", ""))
            
            return {
                "messages": [
                    AIMessage(content=f"## 📸 Análise do Criativo\n\n{analysis}")
                ],
                "analysis_results": {
                    "type": "image_analysis",
                    "analysis": analysis,
                    "creative_data": creative_data
                },
                "next_agent": END
            }
        
        except Exception as e:
            self.logger.error(f"Erro ao analisar criativo: {e}")
            return {
                "messages": [
                    AIMessage(content=f"❌ Erro ao analisar criativo: {str(e)}")
                ],
                "next_agent": END
            }
    
    def _analyze_image(self, image_base64: str, context: str = "") -> str:
        """
        Analisa uma imagem usando GPT-4o com visão
        
        Args:
            image_base64: Imagem em base64
            context: Contexto adicional sobre a imagem
        
        Returns:
            Análise textual da imagem
        """
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """Você é um especialista em análise de criativos para marketing digital.
Analise a imagem fornecida e forneça:
1. Descrição detalhada do conteúdo visual
2. Elementos principais (texto, cores, pessoas, produtos, etc.)
3. Mensagem transmitida
4. Qualidade e adequação para campanhas Meta Ads
5. Sugestões de melhoria se aplicável
6. Palavras-chave e temas identificados
7. Adequação para diferentes objetivos de campanha (tráfego, conversão, alcance, etc.)

Seja específico e detalhado na análise."""),
            ("user", [
                {
                    "type": "text",
                    "text": f"""Analise esta imagem para uso em campanhas Meta Ads.
{f'Contexto adicional: {context}' if context else ''}

Forneça uma análise completa e estruturada."""
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{image_base64}"
                    }
                }
            ])
        ])
        
        chain = prompt_template | self.llm
        response = chain.invoke({})
        
        return response.content if hasattr(response, 'content') else str(response)
    
    def analyze_image_from_bytes(
        self,
        image_bytes: bytes,
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Analisa uma imagem a partir de bytes (método auxiliar para uso direto)
        
        Args:
            image_bytes: Dados da imagem em bytes
            context: Contexto adicional
        
        Returns:
            Dicionário com análise
        """
        if not self.llm:
            return {
                "error": "OpenAI API Key não configurado",
                "analysis": None
            }
        
        try:
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')
            analysis = self._analyze_image(image_base64, context)
            
            return {
                "success": True,
                "analysis": analysis,
                "error": None
            }
        except Exception as e:
            self.logger.error(f"Erro ao analisar imagem: {e}")
            return {
                "success": False,
                "analysis": None,
                "error": str(e)
            }

