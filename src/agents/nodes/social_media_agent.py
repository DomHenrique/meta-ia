"""
Social Media Agent - Manages social media posts and content
"""

from typing import Dict, Any, List, Optional
from langchain_core.messages import AIMessage
from src.agents.states.state import AgentState
from src.agents.tools.social_media_tools import social_media_tool


class SocialMediaAgent:
    """Agente especializado em gerenciar postagens e conteúdo de mídias sociais"""
    
    def __init__(self):
        self.name = "social_media_agent"
    
    def run(self, state: AgentState) -> Dict[str, Any]:
        """Processa solicitações relacionadas a postagens em mídias sociais"""
        # Obter informações do estado
        messages = state.get("messages", [])
        session_info = state.get("session_info", {})
        
        # Extrair a solicitação do cliente
        client_request = ""
        for msg in reversed(messages):
            if hasattr(msg, 'content') and msg.content:
                client_request = msg.content
                break
        
        # Processar a solicitação
        response_content = self._process_social_media_request(client_request, session_info)
        
        return {
            "messages": [
                AIMessage(
                    content=response_content
                )
            ]
        }
    
    def _process_social_media_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Processa solicitações específicas de mídias sociais"""
        # Verificar se a ferramenta de mídias sociais está disponível
        from src.agents.tools.social_media_tools import social_media_tool
        if social_media_tool is None:
            return "❌ Não foi possível inicializar a ferramenta de mídias sociais. Verifique as configurações."
        
        # Identificar o tipo de solicitação
        if "publicar" in request.lower() and "imagem" in request.lower():
            return self._handle_publish_image_request(request, session_info)
        elif "publicar" in request.lower():
            return self._handle_publish_text_request(request, session_info)
        elif "detalhes" in request.lower() and "postagem" in request.lower():
            return self._handle_post_details_request(request, session_info)
        elif "exportar" in request.lower() and "postagem" in request.lower():
            return self._handle_export_posts_request(request, session_info)
        elif "usuário" in request.lower() or "usuaria" in request.lower():
            return self._handle_user_details_request(request, session_info)
        else:
            return self._handle_general_social_media_request(request, session_info)
    
    def _handle_publish_text_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações de publicação de texto"""
        response_lines = []
        response_lines.append("## 📝 Publicação de Postagem de Texto")
        response_lines.append("")
        response_lines.append("Para publicar uma postagem de texto, preciso das seguintes informações:")
        response_lines.append("- ID da página")
        response_lines.append("- Token de acesso")
        response_lines.append("- Mensagem a ser publicada")
        response_lines.append("")
        response_lines.append("Exemplo de uso:")
        response_lines.append("```")
        response_lines.append("social_media_tool.publish_post(")
        response_lines.append("    page_id='123456789',")
        response_lines.append("    access_token='seu_token_de_acesso',")
        response_lines.append("    message='Olá, esta é uma postagem de exemplo!'")
        response_lines.append(")")
        response_lines.append("```")
        response_lines.append("")
        response_lines.append("A postagem será publicada na página especificada.")
        
        return "\n".join(response_lines)
    
    def _handle_publish_image_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações de publicação com imagem"""
        response_lines = []
        response_lines.append("## 📷 Publicação de Postagem com Imagem")
        response_lines.append("")
        response_lines.append("Para publicar uma postagem com imagem, preciso das seguintes informações:")
        response_lines.append("- ID da página")
        response_lines.append("- Token de acesso")
        response_lines.append("- Mensagem a ser publicada")
        response_lines.append("- Caminho para o arquivo de imagem")
        response_lines.append("")
        response_lines.append("Exemplo de uso:")
        response_lines.append("```")
        response_lines.append("social_media_tool.publish_post_with_image(")
        response_lines.append("    page_id='123456789',")
        response_lines.append("    access_token='seu_token_de_acesso',")
        response_lines.append("    message='Olá, esta é uma postagem com imagem!',")
        response_lines.append("    image_path='/caminho/para/imagem.jpg'")
        response_lines.append(")")
        response_lines.append("```")
        response_lines.append("")
        response_lines.append("A postagem será publicada na página especificada com a imagem anexada.")
        
        return "\n".join(response_lines)
    
    def _handle_post_details_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações de detalhes de postagens"""
        response_lines = []
        response_lines.append("## 📊 Detalhes das Postagens")
        response_lines.append("")
        response_lines.append("Para obter detalhes das postagens de uma página, preciso das seguintes informações:")
        response_lines.append("- ID da página")
        response_lines.append("- Token de acesso")
        response_lines.append("")
        response_lines.append("Exemplo de uso:")
        response_lines.append("```")
        response_lines.append("posts = social_media_tool.get_post_details(")
        response_lines.append("    page_id='123456789',")
        response_lines.append("    access_token='seu_token_de_acesso'")
        response_lines.append(")")
        response_lines.append("```")
        response_lines.append("")
        response_lines.append("Serão retornados detalhes como:")
        response_lines.append("- ID da postagem")
        response_lines.append("- Mensagem")
        response_lines.append("- Data de criação")
        response_lines.append("- Número de curtidas")
        response_lines.append("- Número de comentários")
        response_lines.append("- Número de compartilhamentos")
        
        return "\n".join(response_lines)
    
    def _handle_export_posts_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações de exportação de postagens"""
        response_lines = []
        response_lines.append("## 📤 Exportação de Detalhes das Postagens")
        response_lines.append("")
        response_lines.append("Para exportar detalhes das postagens para um arquivo JSON, preciso das seguintes informações:")
        response_lines.append("- ID da página")
        response_lines.append("- Token de acesso")
        response_lines.append("")
        response_lines.append("Exemplo de uso:")
        response_lines.append("```")
        response_lines.append("filename = social_media_tool.export_post_details_to_json(")
        response_lines.append("    page_id='123456789',")
        response_lines.append("    access_token='seu_token_de_acesso'")
        response_lines.append(")")
        response_lines.append("```")
        response_lines.append("")
        response_lines.append("Os detalhes das postagens serão exportados para um arquivo JSON.")
        
        return "\n".join(response_lines)
    
    def _handle_user_details_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações de detalhes do usuário"""
        response_lines = []
        response_lines.append("## 👤 Detalhes do Usuário")
        response_lines.append("")
        response_lines.append("Para obter detalhes do usuário do Facebook, preciso do token de acesso:")
        response_lines.append("")
        response_lines.append("Exemplo de uso:")
        response_lines.append("```")
        response_lines.append("user_data = social_media_tool.get_user_details(")
        response_lines.append("    access_token='seu_token_de_acesso'")
        response_lines.append(")")
        response_lines.append("```")
        response_lines.append("")
        response_lines.append("Serão retornados detalhes como:")
        response_lines.append("- ID do usuário")
        response_lines.append("- Nome")
        response_lines.append("- Email (se disponível)")
        
        return "\n".join(response_lines)
    
    def _handle_general_social_media_request(self, request: str, session_info: Dict[str, Any]) -> str:
        """Trata solicitações gerais de mídias sociais"""
        response_lines = []
        response_lines.append("## 🌐 Gerenciamento de Mídias Sociais")
        response_lines.append("")
        response_lines.append("Posso ajudá-lo com as seguintes tarefas de mídias sociais:")
        response_lines.append("")
        response_lines.append("### 📝 Publicações")
        response_lines.append("- Publicar postagens de texto")
        response_lines.append("- Publicar postagens com imagens")
        response_lines.append("")
        response_lines.append("### 📊 Análise")
        response_lines.append("- Obter detalhes das postagens")
        response_lines.append("- Exportar dados das postagens para JSON")
        response_lines.append("")
        response_lines.append("### 👤 Informações do Usuário")
        response_lines.append("- Obter detalhes do usuário do Facebook")
        response_lines.append("")
        response_lines.append("Para realizar qualquer uma dessas tarefas, preciso que você forneça:")
        response_lines.append("- ID da página (para postagens e análise)")
        response_lines.append("- Token de acesso do Facebook")
        response_lines.append("- Detalhes específicos da tarefa solicitada")
        response_lines.append("")
        response_lines.append("Por favor, especifique qual tarefa você gostaria de realizar.")
        
        return "\n".join(response_lines)