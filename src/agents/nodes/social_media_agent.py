"""
Social Media Agent - Manages social media posts and content autonomously.
"""

import json
from typing import Dict, Any, Optional

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers.json import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from src.agents.states.state import AgentState
from src.agents.tools.social_media_tools import social_media_tool
from src.config.settings import Settings


class SocialMediaAgent:
    """
    Agente autônomo que usa um LLM para entender solicitações de mídia social
    e executar as ferramentas apropriadas.
    """

    def __init__(self):
        self.name = "social_media_agent"
        self.settings = Settings()
        self.llm = None
        if self.settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",
                temperature=0,
                model_kwargs={"response_format": {"type": "json_object"}},
            )

    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Ponto de entrada do agente. Processa a solicitação de mídia social.
        """
        if not self.llm:
            return {
                "messages": [
                    AIMessage(content="❌ O Social Media Agent requer uma chave de API da OpenAI para funcionar.")
                ]
            }
        
        # 1. Obter a solicitação do usuário
        user_query = self._get_user_query(state)
        if not user_query:
            return {
                "messages": [AIMessage(content="Não encontrei uma solicitação de mídia social para processar.")]
            }

        # 2. Usar LLM para decidir qual ferramenta chamar
        tool_call_request = self._decide_tool_call(user_query)
        if not tool_call_request or "tool_name" not in tool_call_request:
            return {"messages": [AIMessage(content="Não consegui determinar qual ação de mídia social realizar a partir da sua solicitação.")]}

        # 3. Executar a ferramenta
        tool_name = tool_call_request["tool_name"]
        tool_params = tool_call_request.get("parameters", {})

        # NOTA: Em um cenário real, o agente deveria gerenciar o access_token
        # e o page_id de forma segura, possivelmente solicitando ao usuário se não estiverem no estado.
        # Aqui, estamos usando placeholders para simplificar.
        if "access_token" not in tool_params:
            tool_params["access_token"] = "DUMMY_ACCESS_TOKEN_REPLACE_ME"
        if "page_id" not in tool_params and tool_name not in ["get_user_details"]:
            tool_params["page_id"] = "DUMMY_PAGE_ID_REPLACE_ME"

        try:
            if not hasattr(social_media_tool, tool_name):
                return {"messages": [AIMessage(content=f"A ferramenta '{tool_name}' não foi encontrada.")]}

            tool_method = getattr(social_media_tool, tool_name)
            result = tool_method(**tool_params)

            # 4. Formatar a resposta e atualizar o estado
            formatted_result = self._format_result_for_user(tool_name, result)
            
            return {
                "messages": [AIMessage(content=formatted_result)],
                "social_media_results": result if isinstance(result, (dict, list)) else str(result)
            }

        except Exception as e:
            error_message = f"Ocorreu um erro ao executar a ação '{tool_name}': {e}"
            return {"messages": [AIMessage(content=error_message)]}

    def _get_user_query(self, state: AgentState) -> Optional[str]:
        """Obtém a solicitação do usuário do estado ou da última mensagem."""
        user_query = state.get("social_media_query")
        if user_query:
            return user_query

        messages = state.get("messages", [])
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage) and msg.content:
                return msg.content
        return None

    def _decide_tool_call(self, user_query: str) -> Optional[Dict]:
        """Usa o LLM para decidir qual ferramenta chamar e com quais parâmetros."""
        tools_description = """
        - publish_post(message: str): Publica uma postagem de texto.
        - publish_post_with_image(message: str, image_path: str): Publica uma postagem com imagem. Requer o caminho do arquivo da imagem.
        - get_post_details(): Obtém detalhes das últimas postagens de uma página.
        - export_post_details_to_json(): Exporta detalhes das postagens para um arquivo JSON.
        - get_user_details(user_id: str = "me"): Obtém detalhes do usuário.
        """

        prompt = ChatPromptTemplate.from_template(
            '''Você é um assistente que analisa uma solicitação de usuário e a traduz em uma chamada de função JSON.

            Ferramentas disponíveis:
            {tools_description}

            Solicitação do usuário: "{user_query}"

            Com base na solicitação, qual ferramenta você deve usar? Se a solicitação contiver texto para uma postagem, extraia-o para o parâmetro "message".

            Responda APENAS com um objeto JSON no seguinte formato:
            {{
                "tool_name": "nome_da_ferramenta",
                "parameters": {{
                    "param1": "valor1"
                }}
            }}
            
            Se a ferramenta não requer parâmetros, retorne um objeto de parâmetros vazio. Não invente valores para os parâmetros.
            '''
        )

        chain = prompt | self.llm | JsonOutputParser()

        try:
            response = chain.invoke({
                "tools_description": tools_description,
                "user_query": user_query
            })
            return response
        except Exception as e:
            print(f"SocialMediaAgent: Erro ao decidir a ferramenta: {e}")
            return None

    def _format_result_for_user(self, tool_name: str, result: Any) -> str:
        """Formata o resultado da ferramenta em uma mensagem amigável para o usuário."""
        if result is None:
            return f"A operação '{tool_name}' não pôde ser concluída. Verifique os parâmetros e tente novamente."

        if "publish_post" in tool_name:
            return f"✅ Postagem publicada com sucesso! O ID da sua postagem é: `{result}`"
        
        if "get_post_details" in tool_name:
            if not result:
                return "Não foram encontradas postagens recentes."
            
            summary = [f"Encontrei {len(result)} postagens recentes:"]
            for post in result[:3]: # Mostra as 3 primeiras
                msg = post.get("Message", "Sem texto")
                likes = post.get("Likes Count", 0)
                comments = post.get("Comments Count", 0)
                summary.append(f"\n- **Post:** \"{msg[:50]}...\"\n  (❤️ {likes} | 💬 {comments})")
            
            if len(result) > 3:
                summary.append("\n...")
                
            return "\n".join(summary)

        if "export_post_details" in tool_name:
            return f"✅ Os detalhes das postagens foram exportados com sucesso para o arquivo: `{result}`"

        if "get_user_details" in tool_name:
            user_name = result.get('name', 'N/A')
            user_id = result.get('id', 'N/A')
            return f"✅ Detalhes do usuário encontrados: \n- **Nome:** {user_name}\n- **ID:** {user_id}"

        # Fallback para outros tipos de resultado
        return f"Resultado da operação '{tool_name}':\n```json\n{json.dumps(result, indent=2, ensure_ascii=False)}\n```"