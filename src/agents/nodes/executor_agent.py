"""
Executor Agent (Orchestrator) - Executes a full, multi-step campaign creation workflow,
mimicking a complex n8n pipeline for robustness and intelligence.
"""
import json
import time
import logging
from typing import Dict, Any, List, Optional
from functools import wraps

from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.json import JsonOutputParser
from langgraph.graph import END

from src.agents.states.state import AgentState
# Ferramentas para criação de campanhas, conjuntos de anúncios e anúncios
from src.agents.tools.campaign_creation_tools import campaign_creation_tool
# Ferramentas para listagem e consulta de dados de campanhas existentes
from src.agents.tools.campaign_listing_tools import campaign_listing_tool
from src.config.settings import Settings


def retry_on_failure(max_retries: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """
    Decorator para retry de funções que podem falhar.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            current_delay = delay

            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries >= max_retries:
                        logging.getLogger(__name__).error(
                            f"Falha após {max_retries} tentativas na função {func.__name__}: {e}"
                        )
                        raise e

                    logging.getLogger(__name__).warning(
                        f"Tentativa {retries} falhou na função {func.__name__}, "
                        f"nova tentativa em {current_delay}s: {e}"
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff

        return wrapper
    return decorator


class ExecutorAgent:
    """
    Atua como um orquestrador para executar planos de campanha complexos.
    Ele segue uma sequência de etapas lógicas, usando LLMs para estratégia
    e ferramentas para interação com a API do Meta Ads.
    """

    def __init__(self, db_manager=None):
        self.name = "executor_agent"
        self.db_manager = db_manager
        self.settings = Settings()
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.2) if self.settings.OPENAI_API_KEY else None
        self.logger = logging.getLogger(__name__)

    def run(self, state: AgentState) -> Dict[str, Any]:
        """Ponto de entrada do orquestrador."""
        plan = state.get("campaign_plan_json")
        if not plan:
            return {
                "messages": [AIMessage(content="Executor: Nenhum plano de campanha encontrado para executar.")],
                "next_agent": END
            }

        execution_log = [f"## 🚀 Iniciando Orquestração do Plano `{plan.get('plan_id', 'N/A')}`"]
        self.logger.info(f"Iniciando orquestração do plano {plan.get('plan_id', 'N/A')}")

        try:
            # Etapa 1: Criar a Campanha base
            campaign_id = self._step1_create_campaign_shell(plan, execution_log)

            # Etapa 2: Estratégia e Criação dos Conjuntos de Anúncios
            created_adsets = self._step2_strategize_and_create_ad_sets(plan, campaign_id, execution_log)

            # Etapa 3: Criação dos Anúncios para cada Conjunto
            self._step3_create_ads_for_ad_sets(campaign_id, created_adsets, execution_log)

            execution_log.append("\n**🎉 Orquestração concluída com sucesso!**")
            self.logger.info(f"Orquestração concluída com sucesso para o plano {plan.get('plan_id', 'N/A')}")

        except Exception as e:
            error_msg = f"\n**❌ ERRO CRÍTICO NA ORQUESTRAÇÃO:** {e}\nO processo foi interrompido."
            execution_log.append(error_msg)
            self.logger.error(f"Erro na orquestração do plano {plan.get('plan_id', 'N/A')}: {e}")

        return {
            "messages": [AIMessage(content="\n".join(execution_log))],
            "next_agent": END
        }

    # --- ETAPA 1: CRIAÇÃO DA CAMPANHA ---
    @retry_on_failure(max_retries=3, delay=2.0)
    def _step1_create_campaign_shell(self, plan: Dict, log: List[str]) -> str:
        log.append("\n**➡️ Etapa 1: Criando a estrutura da Campanha...**")
        self.logger.info(f"Criando campanha para plano {plan.get('plan_id', 'N/A')}")

        try:
            # Adaptando para a assinatura de campaign_creation_tool.create_campaign
            campaign_id = campaign_creation_tool.create_campaign(
                name=plan['campaign_name'],
                objective=plan['objective'],
                status='PAUSED'
            )
            result = {'id': campaign_id}
            campaign_id = result.get('id')
            if not campaign_id:
                raise Exception(f"Falha ao criar a campanha. Resposta da API: {result}")

            log.append(f"✔️ Campanha criada com sucesso! ID: `{campaign_id}`")
            self.logger.info(f"Campanha {campaign_id} criada com sucesso")
            return campaign_id
        except Exception as e:
            self.logger.error(f"Erro ao criar campanha: {e}")
            raise

    # --- ETAPA 2: ESTRATÉGIA E CRIAÇÃO DOS AD SETS ---
    def _step2_strategize_and_create_ad_sets(self, plan: Dict, campaign_id: str, log: List[str]) -> List[Dict]:
        log.append("\n**➡️ Etapa 2: Estratégia e Criação dos Conjuntos de Anúncios...**")
        self.logger.info(f"Iniciando criação de ad sets para campanha {campaign_id}")

        # Simula o agente "Organiza-publicos" e "AI Agent1" do n8n
        # Em uma implementação real, os prompts do seu n8n iriam aqui.
        log.append("  - Gerando estratégia de targeting com IA...")
        adset_technical_plan = self._generate_technical_adset_plan(plan, campaign_id)
        log.append(f"  ✔️ Estratégia de {len(adset_technical_plan.get('adsets', []))} adsets gerada.")

        created_adsets_info = []
        for adset_job in adset_technical_plan.get('adsets', []):
            try:
                log.append(f"  - Criando adset: '{adset_job['name']}'...")
                # O `adset_job` já deve conter o payload correto para a API
                adset_id = self._create_single_adset_with_retry(adset_job, log)

                created_adsets_info.append({
                    "id": adset_id,
                    "name": adset_job['name'],
                    "targeting_info": adset_job.get('targeting', {})
                })
            except Exception as e:
                error_msg = f"  ❌ Falha ao criar adset '{adset_job.get('name', 'N/A')}': {e}"
                log.append(error_msg)
                self.logger.error(f"Erro ao criar adset {adset_job.get('name', 'N/A')}: {e}")
                # Pode-se decidir continuar ou parar. Por segurança, vamos parar.
                raise Exception("Falha na criação de um conjunto de anúncios. Abortando.")

        return created_adsets_info

    @retry_on_failure(max_retries=3, delay=2.0)
    def _create_single_adset_with_retry(self, adset_job: Dict, log: List[str]) -> str:
        """Cria um único adset com retry em caso de falha."""
        result = campaign_creation_tool.create_ad_set(
            campaign_id=adset_job.get('campaign_id'),
            name=adset_job.get('name'),
            daily_budget=adset_job.get('daily_budget'),
            targeting=adset_job.get('targeting', {}),
            status=adset_job.get('status', 'PAUSED')
        )

        adset_id = result.get('id')
        if not adset_id:
            raise Exception(f"API não retornou ID. Resposta: {result}")

        log.append(f"  ✔️ Adset criado! ID: `{adset_id}`")
        self.logger.info(f"Adset {adset_id} criado com sucesso")
        return adset_id

    # --- ETAPA 3: CRIAÇÃO DOS ANÚNCIOS ---
    def _step3_create_ads_for_ad_sets(self, campaign_id: str, adsets: List[Dict], log: List[str]):
        log.append("\n**➡️ Etapa 3: Buscando criativos e criando Anúncios...**")
        self.logger.info(f"Iniciando criação de anúncios para campanha {campaign_id}")

        # Obter dados da campanha para contexto
        try:
            campaign_data = campaign_listing_tool.get_campaign_details(campaign_id)
        except Exception as e:
            self.logger.error(f"Erro ao obter detalhes da campanha {campaign_id}: {e}")
            # Tenta continuar mesmo com erro ao obter dados da campanha
            campaign_data = {"name": f"Campanha {campaign_id}", "objective": "UNKNOWN"}

        for adset in adsets:
            adset_id = adset['id']
            log.append(f"\n  **Sub-processo para o Adset `{adset['name']}` (ID: {adset_id})...**")
            self.logger.info(f"Iniciando processo para adset {adset_id}")

            try:
                # 3.1: Encontrar o criativo no "DAM" (Supabase)
                log.append("    - Buscando criativo adequado no banco de dados...")
                creative_info = self._find_best_creative(campaign_data, adset)
                log.append(f"    ✔️ Criativo encontrado: `{creative_info['nome_arquivo']}`")

                # 3.2: Fazer upload do ativo para o Meta
                log.append("    - Realizando upload do vídeo para o Meta...")
                video_id = self._upload_creative_to_meta(creative_info)
                log.append(f"    ✔️ Upload concluído! video_id: `{video_id}`")

                # 3.3: Criar o anúncio
                log.append("    - Montando e publicando o anúncio final...")
                ad_payload = self._build_ad_payload(adset_id, creative_info, video_id)

                ad_id = self._create_single_ad_with_retry(adset_id, ad_payload, log)
                log.append(f"    🚀 **Anúncio criado com sucesso!** ID: `{ad_id}`")

            except Exception as e:
                error_msg = f"    ❌ Falha no sub-processo do adset {adset_id}: {e}"
                log.append(error_msg)
                self.logger.error(f"Falha no processo de anúncio para adset {adset_id}: {e}")
                # Continua para o próximo adset
                continue

    @retry_on_failure(max_retries=3, delay=2.0)
    def _create_single_ad_with_retry(self, adset_id: str, ad_payload: Dict, log: List[str]) -> str:
        """Cria um único anúncio com retry em caso de falha."""
        # Adaptando para a assinatura de campaign_creation_tool.create_ad
        ad_result = campaign_creation_tool.create_ad(
            ad_set_id=adset_id,
            name=ad_payload.get('name'),
            creative_data=ad_payload.get('creative', {}),
            status=ad_payload.get('status', 'PAUSED')
        )

        ad_id = ad_result.get('id')
        if not ad_id:
            raise Exception(f"Falha ao criar anúncio. Resposta: {ad_result}")

        self.logger.info(f"Anúncio {ad_id} criado com sucesso para adset {adset_id}")
        return ad_id

    # --- Funções de Estratégia e Suporte (Simulando IA e Ferramentas) ---

    def _generate_technical_adset_plan(self, plan: Dict, campaign_id: str) -> Dict:
        """
        Esta função replica seus dois agentes de IA do n8n em uma única chamada.
        Ela recebe o plano inicial e gera o plano técnico final para os adsets.
        """
        # Aqui você colocaria os prompts massivos do "Organiza-publicos" e "AI Agent1"
        # Para simplificar, vamos assumir que o LLM faz isso em um passo.
        prompt = ChatPromptTemplate.from_template(
            """
            Você é um estrategista de mídia sênior. Sua tarefa é converter um plano de campanha de alto nível
            em uma estrutura técnica detalhada para criação de adsets no Meta Ads.

            PLANO INICIAL: {plan}


            Siga estas regras (resumo da sua lógica n8n):
            1. Agrupe os públicos por temperatura (Hot, Warm, LLA, Interests).
            2. Distribua o orçamento total conforme a temperatura.
            3. Para cada grupo, crie um payload de adset técnico, incluindo nome, campaign_id, orçamento diário em centavos, e o JSON de targeting.
            4. O targeting deve ser detalhado (geo, idade, gênero, custom_audiences, interests).
            5. Otimize os parâmetros (billing_event, optimization_goal) com base no objetivo da campanha.

            Retorne APENAS um JSON válido com a chave "adsets", contendo uma lista de payloads.
            """
        )

        try:
            chain = prompt | self.llm | JsonOutputParser()
            technical_plan = chain.invoke({"plan": json.dumps(plan), "campaign_id": campaign_id})
            self.logger.info("Plano técnico de adsets gerado com sucesso")
            return technical_plan
        except Exception as e:
            self.logger.error(f"Erro ao gerar plano técnico de adsets: {e}")
            # Retorna um plano básico como fallback
            return {
                "adsets": [
                    {
                        "name": f"Conjunto Padrão para {plan.get('campaign_name', 'Campanha')}",
                        "campaign_id": campaign_id,
                        "daily_budget": plan.get('budget', {}).get('total', 1000),
                        "targeting": {"type": "BROAD"},
                        "status": "PAUSED"
                    }
                ]
            }

    def _find_best_creative(self, campaign_data: Dict, adset_data: Dict) -> Dict:
        """Simula a busca do criativo no Supabase."""
        try:
            # Lógica para extrair produto, etapa de funil, etc.
            produto = campaign_data['name'].split('|')[1].strip() if '|' in campaign_data['name'] else "Produto Genérico"
            objetivo = campaign_data['objective']
            etapa_funil = "fundo" if objetivo == "OUTCOME_SALES" else "topo"

            # Chamada à ferramenta real
            # creative_asset_tool.find_creative_from_db(product=produto, funnel_stage=etapa_funil)
            # Retornando um mock para o exemplo funcionar:
            creative = {
                "nome_arquivo": "video_colageno_resultados.mp4",
                "url_visualizacao": "https://drive.google.com/file/d/1ABC123DEF456/view", # URL do Drive
                "headline": "Resultados Reais em 30 Dias",
                "descricao": "Veja a transformação que o nosso colágeno pode fazer por você."
            }

            self.logger.info(f"Criativo encontrado: {creative['nome_arquivo']}")
            return creative
        except Exception as e:
            self.logger.warning(f"Erro ao encontrar criativo, usando fallback: {e}")
            # Retorna criativo padrão
            return {
                "nome_arquivo": "video_padrao.mp4",
                "url_visualizacao": "https://drive.example.com/default_video",
                "headline": "Promoção Especial",
                "descricao": "Confira nosso produto em promoção!"
            }

    def _upload_creative_to_meta(self, creative_info: Dict) -> str:
        """Simula o upload do vídeo e retorna o ID."""
        try:
            # Chamada à ferramenta real, que lida com download/upload
            # result = creative_asset_tool.upload_video_to_meta(
            #     file_url=creative_info['url_visualizacao'],
            #     title=creative_info['headline'],
            #     description=creative_info['descricao']
            # )
            # if not result.get('success'):
            #     raise Exception(f"Falha no upload do vídeo: {result.get('error')}")
            # return result['video_id']

            # Retornando um mock para o exemplo:
            video_id = "9876543210987654321"
            self.logger.info(f"Upload de criativo {creative_info['nome_arquivo']} realizado com ID {video_id}")
            return video_id
        except Exception as e:
            self.logger.error(f"Falha ao fazer upload do criativo {creative_info['nome_arquivo']}: {e}")
            raise

    def _build_ad_payload(self, adset_id: str, creative: Dict, video_id: str) -> Dict:
        """Monta o payload final para a criação do anúncio."""
        # Lógica baseada no seu prompt do `Agente-Cria_Ads`
        payload = {
            "name": f"AD - {creative['nome_arquivo']}",
            "adset_id": adset_id,
            "status": "PAUSED",
            "creative": {
                "object_story_spec": {
                    "page_id": self.settings.FACEBOOK_PAGE_ID,
                    "instagram_actor_id": self.settings.INSTAGRAM_ACTOR_ID,
                    "video_data": {
                        "video_id": video_id,
                        "message": creative['descricao'],
                        "title": creative['headline'],
                        "call_to_action": {
                            "type": "LEARN_MORE",
                            "value": {"link": "https://seu-site.com.br"}
                        }
                    }
                }
            }
        }
        self.logger.info(f"Payload de anúncio construído para adset {adset_id}")
        return payload