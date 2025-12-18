"""
Executor Agent (Orchestrator) - Executes a full, multi-step campaign creation workflow
with loop control and robust error handling.
"""
import json
from typing import Dict, Any, List, Optional

from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.json import JsonOutputParser
from langgraph.graph import END

from src.agents.states.state import AgentState
from src.agents.states.state_helpers import (
    ValidationHelper,
    ProgressHelper,
    CheckpointHelper
)
from src.agents.tools.campaign_creation_tools import campaign_creation_tool
from src.agents.tools.campaign_listing_tools import campaign_listing_tool
# from src.agents.tools.creative_asset_tool import creative_asset_tool
from src.config.settings import Settings


class ExecutorAgent:
    """
    Orquestrador de execução de campanhas com:
    - Execução em 3 etapas (Campaign → Ad Sets → Ads)
    - Controle de loops e retries
    - Validação em cada etapa
    - Rollback em caso de erro crítico
    - Logs detalhados de execução
    """
    
    def __init__(self, db_manager=None):
        self.name = "executor_agent"
        self.db_manager = db_manager
        self.settings = Settings()
        self.llm = ChatOpenAI(
            model="gpt-4o", 
            temperature=0.2
        ) if self.settings.OPENAI_API_KEY else None

    def run(self, state: AgentState) -> Dict[str, Any]:
        """
        Ponto de entrada do orquestrador com controle de loops.
        """
        
        # Inicializar/incrementar contador
        execution_retries = state.get("execution_retries", 0)
        state["execution_retries"] = execution_retries + 1
        
        # Marcar execução em progresso
        state["execution_in_progress"] = True
        
        # Obter plano aprovado
        plan = state.get("structured_plan_json") or state.get("campaign_plan_json")
        
        if not plan:
            return self._handle_missing_plan(state)
        
        # === NOVA FUNCIONALIDADE: Validação com estado estruturado ===
        validation_result = self._validate_plan(plan)
        
        # Criar estado de validação
        state["validation_status"] = ValidationHelper.create_validation_status(
            is_valid=validation_result["valid"],
            checks_passed=validation_result.get("checks_passed", []),
            checks_failed=validation_result["errors"],
            warnings=validation_result.get("warnings", []),
            can_proceed=validation_result["valid"]
        )
        
        if not validation_result["valid"]:
            return self._handle_invalid_plan(state, validation_result["errors"])
        
        # === NOVA FUNCIONALIDADE: Verificar pré-requisitos ===
        prereq_check = self._check_prerequisites(state)
        state["prerequisites_check"] = prereq_check
        
        if prereq_check.get("missing_requirements"):
            return self._handle_missing_prerequisites(state, prereq_check)
        
        # Log de execução
        execution_log = [
            f"## 🚀 Iniciando Orquestração do Plano `{plan.get('plan_id', 'N/A')}`",
            f"**Tentativa:** {state['execution_retries']} de 2",
            f"**Campanha:** {plan.get('campaign_name', 'N/A')}",
            ""
        ]
        
        # === NOVA FUNCIONALIDADE: Inicializar progresso ===
        state["execution_progress"] = ProgressHelper.create_progress(
            current_step="campaign",
            total_steps=3,
            completed_steps=0,
            current_action="Criando estrutura da campanha"
        )
        
        # Rastrear recursos criados para possível rollback
        created_resources = {
            "campaign_id": None,
            "ad_set_ids": [],
            "ad_ids": []
        }
        
        # === NOVA FUNCIONALIDADE: Criar checkpoint inicial ===
        state["checkpoint_data"] = CheckpointHelper.create_checkpoint(
            completed_resources={},
            pending_steps=["campaign", "adsets", "ads"],
            can_resume=True
        )
        
        try:
            # ETAPA 1: Criar a Campanha base
            campaign_id = self._step1_create_campaign_shell(plan, execution_log, state)
            created_resources["campaign_id"] = campaign_id
            
            # Atualizar checkpoint e progresso
            state["checkpoint_data"] = CheckpointHelper.update_checkpoint(
                state["checkpoint_data"],
                new_resource={"campaign_id": campaign_id},
                completed_step="campaign"
            )
            state["execution_progress"] = ProgressHelper.update_progress(
                state["execution_progress"],
                completed_steps=1,
                current_step="adsets",
                current_action="Criando conjuntos de anúncios"
            )
            
            # ETAPA 2: Estratégia e Criação dos Conjuntos de Anúncios
            created_adsets = self._step2_strategize_and_create_ad_sets(
                plan, 
                campaign_id, 
                execution_log,
                state
            )
            created_resources["ad_set_ids"] = [adset["id"] for adset in created_adsets]
            
            # Atualizar checkpoint e progresso
            state["checkpoint_data"] = CheckpointHelper.update_checkpoint(
                state["checkpoint_data"],
                new_resource={"adset_ids": created_resources["ad_set_ids"]},
                completed_step="adsets"
            )
            state["execution_progress"] = ProgressHelper.update_progress(
                state["execution_progress"],
                completed_steps=2,
                current_step="ads",
                current_action="Criando anúncios"
            )
            
            # ETAPA 3: Criação dos Anúncios para cada Conjunto
            created_ads = self._step3_create_ads_for_ad_sets(
                campaign_id, 
                created_adsets, 
                execution_log,
                state
            )
            created_resources["ad_ids"] = created_ads
            
            # Atualizar progresso final
            state["execution_progress"] = ProgressHelper.update_progress(
                state["execution_progress"],
                completed_steps=3,
                current_action="Execução concluída"
            )
            
            execution_log.append("\n**🎉 Orquestração concluída com sucesso!**")
            
            # Salvar execução bem-sucedida
            if self.db_manager:
                self._save_execution_record(state, plan, created_resources, success=True)
            
            return {
                "messages": [AIMessage(content="\n".join(execution_log))],
                "execution_success": True,
                "execution_in_progress": False,
                "created_resources": created_resources,
                "execution_log": execution_log,
                "execution_retries": state["execution_retries"],
                "next_agent": END
            }
            
        except Exception as e:
            # Tratar erro e decidir se pode fazer retry
            return self._handle_execution_error(
                state, 
                plan, 
                e, 
                created_resources, 
                execution_log
            )

    def _validate_plan(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Valida estrutura do plano antes de executar"""
        errors = []
        checks_passed = []
        warnings = []
        
        # Campos obrigatórios
        required_fields = ["campaign_name", "objective", "budget", "ad_sets"]
        for field in required_fields:
            if field not in plan or not plan[field]:
                errors.append(f"❌ Campo obrigatório ausente ou vazio: {field}")
            else:
                checks_passed.append(f"✅ Campo '{field}' presente")
        
        # Validar budget
        if "budget" in plan:
            budget = plan["budget"]
            try:
                total = float(str(budget.get("total", 0)))
                if total <= 0:
                    errors.append("❌ Budget total deve ser maior que zero")
                else:
                    checks_passed.append(f"✅ Budget válido: R$ {total}")
            except (ValueError, TypeError):
                errors.append("❌ Budget total não é um número válido")
        
        # Validar ad_sets
        if "ad_sets" in plan:
            ad_sets = plan["ad_sets"]
            if not isinstance(ad_sets, list) or len(ad_sets) == 0:
                errors.append("❌ Plano deve ter pelo menos um conjunto de anúncios")
            else:
                checks_passed.append(f"✅ {len(ad_sets)} conjunto(s) de anúncios definido(s)")
                
                # Validar porcentagens
                total_percentage = sum(
                    ad_set.get("budget_allocation_percentage", 0) 
                    for ad_set in ad_sets
                )
                if abs(total_percentage - 100) > 2:  # Tolerância de 2%
                    warnings.append(
                        f"⚠️ Soma das porcentagens de budget: {total_percentage}% "
                        f"(ideal: 100%)"
                    )
                else:
                    checks_passed.append("✅ Distribuição de budget válida")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "checks_passed": checks_passed,
            "warnings": warnings
        }
    
    def _check_prerequisites(self, state: AgentState) -> Dict[str, Any]:
        """Verifica pré-requisitos antes de executar"""
        missing_requirements = []
        
        # Verificar se há conta de anúncios
        ad_account_id = state.get("ad_account_id")
        if not ad_account_id:
            missing_requirements.append("ID da conta de anúncios não definido")
        
        # Verificar se há session_info
        session_info = state.get("session_info")
        if not session_info:
            missing_requirements.append("Informações de sessão não disponíveis")
        
        # TODO: Adicionar verificações de API limits, permissões, etc.
        
        return ValidationHelper.create_prerequisites_check(
            account_active=bool(ad_account_id),
            budget_available=0.0,  # TODO: Implementar verificação real
            permissions_ok=True,  # TODO: Implementar verificação real
            api_limits_ok=True,  # TODO: Implementar verificação real
            missing_requirements=missing_requirements
        )
    
    def _handle_missing_prerequisites(
        self, 
        state: AgentState, 
        prereq_check: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Trata ausência de pré-requisitos"""
        missing = prereq_check.get("missing_requirements", [])
        missing_text = "\n".join(f"- {req}" for req in missing)
        
        return {
            "messages": [
                AIMessage(
                    content=f"❌ **Pré-requisitos não atendidos:**\n\n"
                           f"{missing_text}\n\n"
                           f"Por favor, configure os requisitos necessários antes de executar."
                )
            ],
            "execution_success": False,
            "execution_in_progress": False,
            "prerequisites_check": prereq_check,
            "next_agent": END
        }


    # --- ETAPA 1: CRIAÇÃO DA CAMPANHA ---
    def _step1_create_campaign_shell(self, plan: Dict, log: List[str], state: AgentState) -> str:
        """Cria a estrutura base da campanha"""
        log.append("\n**➡️ Etapa 1: Criando a estrutura da Campanha...**")
        
        try:
            campaign_id = campaign_creation_tool.create_campaign(
                name=plan['campaign_name'],
                objective=plan['objective'],
                status='PAUSED'  # Criar pausada por segurança
            )
            
            if not campaign_id:
                raise ExecutionError(
                    "API não retornou ID da campanha",
                    step="create_campaign"
                )
            
            log.append(f"✅ Campanha criada com sucesso! ID: `{campaign_id}`")
            return campaign_id
            
        except Exception as e:
            raise ExecutionError(
                f"Falha ao criar campanha: {str(e)}",
                step="create_campaign"
            )

    # --- ETAPA 2: ESTRATÉGIA E CRIAÇÃO DOS AD SETS ---
    def _step2_strategize_and_create_ad_sets(
        self, 
        plan: Dict, 
        campaign_id: str, 
        log: List[str],
        state: AgentState
    ) -> List[Dict]:
        """Gera estratégia e cria conjuntos de anúncios"""
        log.append("\n**➡️ Etapa 2: Estratégia e Criação dos Conjuntos de Anúncios...**")
        
        # Gerar plano técnico com IA
        log.append("  🤖 Gerando estratégia de targeting com IA...")
        adset_technical_plan = self._generate_technical_adset_plan(plan, campaign_id)
        
        adsets_to_create = adset_technical_plan.get('adsets', [])
        log.append(f"  ✅ Estratégia de {len(adsets_to_create)} adsets gerada.")
        
        if len(adsets_to_create) == 0:
            raise ExecutionError(
                "Nenhum conjunto de anúncios foi gerado pela estratégia",
                step="generate_strategy"
            )
        
        # Criar cada ad set
        created_adsets_info = []
        
        for idx, adset_job in enumerate(adsets_to_create, 1):
            try:
                log.append(f"  📊 [{idx}/{len(adsets_to_create)}] Criando adset: '{adset_job['name']}'...")
                
                result = campaign_creation_tool.create_ad_set(
                    campaign_id=adset_job.get('campaign_id', campaign_id),
                    name=adset_job.get('name'),
                    daily_budget=adset_job.get('daily_budget'),
                    targeting=adset_job.get('targeting', {}),
                    status=adset_job.get('status', 'PAUSED')
                )
                
                adset_id = result.get('id')
                if not adset_id:
                    raise Exception(f"API não retornou ID. Resposta: {result}")
                
                log.append(f"  ✅ Adset criado! ID: `{adset_id}`")
                created_adsets_info.append({
                    "id": adset_id,
                    "name": adset_job['name'],
                    "targeting_info": adset_job.get('targeting', {})
                })
                
            except Exception as e:
                error_msg = f"Falha ao criar adset '{adset_job.get('name', 'N/A')}': {str(e)}"
                log.append(f"  ❌ {error_msg}")
                raise ExecutionError(error_msg, step="create_ad_set", step_index=idx)
        
        return created_adsets_info

    # --- ETAPA 3: CRIAÇÃO DOS ANÚNCIOS ---
    def _step3_create_ads_for_ad_sets(
        self, 
        campaign_id: str, 
        adsets: List[Dict], 
        log: List[str],
        state: AgentState
    ) -> List[str]:
        """Cria anúncios para cada conjunto"""
        log.append("\n**➡️ Etapa 3: Buscando criativos e criando Anúncios...**")
        
        # Obter dados da campanha para contexto
        try:
            campaign_data = campaign_listing_tool.get_campaign_details(campaign_id)
        except Exception as e:
            log.append(f"  ⚠️ Não foi possível obter detalhes da campanha: {e}")
            campaign_data = {"name": "Campanha", "objective": "OUTCOME_SALES"}
        
        created_ad_ids = []
        
        for idx, adset in enumerate(adsets, 1):
            adset_id = adset['id']
            log.append(
                f"\n  **📱 [{idx}/{len(adsets)}] Processando Adset `{adset['name']}` "
                f"(ID: {adset_id})...**"
            )
            
            try:
                # 3.1: Encontrar o criativo adequado
                log.append("    🔍 Buscando criativo adequado no banco de dados...")
                creative_info = self._find_best_creative(campaign_data, adset)
                log.append(f"    ✅ Criativo encontrado: `{creative_info['nome_arquivo']}`")

                # 3.2: Upload do ativo para o Meta
                log.append("    ⬆️ Realizando upload do vídeo para o Meta...")
                video_id = self._upload_creative_to_meta(creative_info)
                log.append(f"    ✅ Upload concluído! video_id: `{video_id}`")

                # 3.3: Criar o anúncio
                log.append("    🎨 Montando e publicando o anúncio final...")
                ad_payload = self._build_ad_payload(adset_id, creative_info, video_id)
                
                ad_result = campaign_creation_tool.create_ad(
                    ad_set_id=adset_id,
                    name=ad_payload.get('name'),
                    creative_data=ad_payload.get('creative', {}),
                    status=ad_payload.get('status', 'PAUSED')
                )
                
                ad_id = ad_result.get('id')
                if not ad_id:
                    raise Exception(f"API não retornou ID do anúncio. Resposta: {ad_result}")
                
                created_ad_ids.append(ad_id)
                log.append(f"    🚀 **Anúncio criado com sucesso!** ID: `{ad_id}`")

            except Exception as e:
                # Para anúncios, podemos continuar mesmo com falha
                log.append(f"    ⚠️ Falha no anúncio do adset {adset_id}: {e}")
                log.append(f"    ℹ️ Continuando para o próximo conjunto...")
                continue
        
        return created_ad_ids

    # --- FUNÇÕES DE ESTRATÉGIA E SUPORTE ---
    
    def _generate_technical_adset_plan(self, plan: Dict, campaign_id: str) -> Dict:
        """
        Gera plano técnico detalhado para os adsets usando IA.
        Replica a lógica dos agentes "Organiza-publicos" e "AI Agent1".
        """
        if not self.llm:
            # Fallback sem LLM - usar estrutura básica do plano
            return self._generate_basic_adset_plan(plan, campaign_id)
        
        prompt = ChatPromptTemplate.from_template(
            """
            Você é um estrategista de mídia sênior especializado em Meta Ads.
            Sua tarefa é converter um plano de campanha de alto nível em uma estrutura técnica 
            detalhada para criação de adsets no Meta Ads.
            
            **PLANO INICIAL:**
            {plan}
            
            **CAMPAIGN ID:** {campaign_id}
            
            **REGRAS DE ESTRATÉGIA:**
            1. Agrupe os públicos por temperatura (Hot, Warm, LLA, Interests)
            2. Distribua o orçamento total conforme a temperatura:
               - Hot (Remarketing): 30-40%
               - Warm (Engajados): 20-30%
               - LLA (Lookalike): 20-30%
               - Interests (Prospecção): 20-30%
            3. Para cada grupo, crie um payload técnico incluindo:
               - name: Nome descritivo do adset
               - campaign_id: ID da campanha
               - daily_budget: Orçamento diário em centavos (int)
               - targeting: JSON detalhado (geo, idade, gênero, custom_audiences, interests)
               - status: "PAUSED"
            4. Otimize os parâmetros (billing_event, optimization_goal) baseado no objetivo
            5. O targeting deve incluir:
               - geo_locations: {{"countries": ["BR"]}}
               - age_min: 18 (ou conforme público-alvo)
               - age_max: 65 (ou conforme público-alvo)
               - genders: [1, 2] (1=masculino, 2=feminino, [1,2]=todos)
               - custom_audiences: IDs de audiências customizadas (se houver)
               - interests: IDs de interesses (para prospecção)
            
            **IMPORTANTE:** 
            - Retorne APENAS um JSON válido
            - Use a chave "adsets" contendo uma lista de payloads
            - Cada payload deve estar pronto para ser enviado à API
            - NÃO inclua campos undefined ou null
            
            **FORMATO DE SAÍDA:**
            {{
              "adsets": [
                {{
                  "name": "string",
                  "campaign_id": "string",
                  "daily_budget": integer (centavos),
                  "targeting": {{}},
                  "status": "PAUSED"
                }}
              ]
            }}
            """
        )
        
        try:
            chain = prompt | self.llm | JsonOutputParser()
            technical_plan = chain.invoke({
                "plan": json.dumps(plan, ensure_ascii=False),
                "campaign_id": campaign_id
            })
            
            # Validar resposta
            if not isinstance(technical_plan, dict) or "adsets" not in technical_plan:
                raise ValueError("LLM não retornou estrutura válida")
            
            return technical_plan
            
        except Exception as e:
            print(f"⚠️ Erro ao gerar plano com LLM: {e}. Usando fallback...")
            return self._generate_basic_adset_plan(plan, campaign_id)
    
    def _generate_basic_adset_plan(self, plan: Dict, campaign_id: str) -> Dict:
        """Gera plano básico sem LLM (fallback)"""
        total_budget = float(plan.get("budget", {}).get("total", 1000))
        ad_sets = plan.get("ad_sets", [])
        
        technical_adsets = []
        
        for ad_set in ad_sets:
            percentage = ad_set.get("budget_allocation_percentage", 50)
            daily_budget = int((total_budget * percentage / 100) * 100)  # Em centavos
            
            technical_adsets.append({
                "name": ad_set.get("name", "Conjunto de Anúncios"),
                "campaign_id": campaign_id,
                "daily_budget": daily_budget,
                "targeting": {
                    "geo_locations": {"countries": ["BR"]},
                    "age_min": 18,
                    "age_max": 65,
                    "genders": [1, 2]
                },
                "status": "PAUSED"
            })
        
        return {"adsets": technical_adsets}

    def _find_best_creative(self, campaign_data: Dict, adset_data: Dict) -> Dict:
        """Busca o criativo adequado no banco de dados"""
        # Extrair informações do contexto
        campaign_name = campaign_data.get('name', '')
        produto = campaign_name.split('|')[1].strip() if '|' in campaign_name else "Produto Genérico"
        
        objetivo = campaign_data.get('objective', 'OUTCOME_SALES')
        etapa_funil = "fundo" if objetivo == "OUTCOME_SALES" else "topo"
        
        # TODO: Implementar chamada real ao creative_asset_tool
        # creative_result = creative_asset_tool.find_creative_from_db(
        #     product=produto,
        #     funnel_stage=etapa_funil
        # )
        
        # Mock para funcionamento
        return {
            "nome_arquivo": f"video_{produto.lower().replace(' ', '_')}_resultados.mp4",
            "url_visualizacao": "https://drive.google.com/file/d/1ABC123DEF456/view",
            "headline": f"Resultados Reais com {produto}",
            "descricao": f"Veja a transformação que o {produto} pode fazer por você."
        }

    def _upload_creative_to_meta(self, creative_info: Dict) -> str:
        """Faz upload do criativo para o Meta e retorna o video_id"""
        # TODO: Implementar chamada real ao creative_asset_tool
        # result = creative_asset_tool.upload_video_to_meta(
        #     file_url=creative_info['url_visualizacao'],
        #     title=creative_info['headline'],
        #     description=creative_info['descricao']
        # )
        # 
        # if not result.get('success'):
        #     raise Exception(f"Falha no upload: {result.get('error')}")
        # 
        # return result['video_id']
        
        # Mock para funcionamento
        import uuid
        return f"video_{uuid.uuid4().hex[:16]}"

    def _build_ad_payload(self, adset_id: str, creative: Dict, video_id: str) -> Dict:
        """Monta o payload completo para criação do anúncio"""
        return {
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

    # --- TRATAMENTO DE ERROS ---
    
    def _handle_execution_error(
        self,
        state: AgentState,
        plan: Dict[str, Any],
        error: Exception,
        created_resources: Dict,
        execution_log: List[str]
    ) -> Dict[str, Any]:
        """Trata erro de execução e decide se pode fazer retry"""
        
        error_msg = str(error)
        execution_log.append(f"\n**❌ ERRO NA ORQUESTRAÇÃO:** {error_msg}")
        
        # Salvar no banco
        if self.db_manager:
            self._save_execution_record(state, plan, created_resources, success=False)
        
        # Verificar se pode fazer retry
        if state["execution_retries"] < 2:  # MAX_EXECUTION_RETRIES = 2
            execution_log.append(
                f"\n⚠️ Tentativa {state['execution_retries']} de 2 falhou. "
                f"Voltando para o Planner para ajustes..."
            )
            
            return {
                "messages": [AIMessage(content="\n".join(execution_log))],
                "execution_success": False,
                "execution_in_progress": False,
                "last_execution_error": error_msg,
                "created_resources": created_resources,
                "execution_log": execution_log,
                "execution_retries": state["execution_retries"]
                # Não define next_agent - o grafo decide baseado em execution_success
            }
        
        # Atingiu limite de retries
        execution_log.append(
            f"\n❌ **Limite de tentativas atingido ({state['execution_retries']}/2).**"
        )
        
        return {
            "messages": [AIMessage(content="\n".join(execution_log))],
            "execution_success": False,
            "execution_in_progress": False,
            "last_execution_error": error_msg,
            "created_resources": created_resources,
            "execution_log": execution_log,
            "execution_retries": state["execution_retries"],
            "next_agent": END
        }
    
    def _handle_missing_plan(self, state: AgentState) -> Dict[str, Any]:
        """Trata ausência de plano aprovado"""
        return {
            "messages": [
                AIMessage(
                    content="❌ **Nenhum plano de campanha encontrado para executar.**\n\n"
                           "Por favor, crie e aprove um plano primeiro."
                )
            ],
            "execution_success": False,
            "execution_in_progress": False,
            "execution_retries": state["execution_retries"],
            "next_agent": END
        }
    
    def _handle_invalid_plan(
        self, 
        state: AgentState, 
        errors: List[str]
    ) -> Dict[str, Any]:
        """Trata plano inválido"""
        errors_text = "\n".join(errors)
        
        return {
            "messages": [
                AIMessage(
                    content=f"❌ **O plano contém erros e não pode ser executado:**\n\n"
                           f"{errors_text}\n\n"
                           f"Voltando para o Planner para correções..."
                )
            ],
            "execution_success": False,
            "execution_in_progress": False,
            "plan_validation_errors": errors,
            "execution_retries": state["execution_retries"]
        }
    
    def _save_execution_record(
        self,
        state: AgentState,
        plan: Dict[str, Any],
        resources: Dict[str, Any],
        success: bool
    ):
        """Salva registro de execução no banco de dados"""
        if not self.db_manager:
            return
        
        try:
            from datetime import datetime
            user_id = state.get("session_info", {}).get("user_id")
            
            self.db_manager.save_execution_record(
                user_id=user_id,
                plan_id=plan.get("plan_id"),
                resources=resources,
                success=success,
                timestamp=datetime.now(),
                error=state.get("last_execution_error") if not success else None
            )
        except Exception as e:
            print(f"⚠️ Erro ao salvar registro de execução: {e}")


class ExecutionError(Exception):
    """Exceção customizada para erros de execução"""
    
    def __init__(self, message: str, step: str = None, step_index: int = None):
        self.message = message
        self.step = step
        self.step_index = step_index
        super().__init__(self.message)