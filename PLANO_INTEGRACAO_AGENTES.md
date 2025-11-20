# 📋 Plano de Integração dos Agentes LangGraph

## 🎯 Objetivo
Integrar o sistema de agentes LangGraph no Meta Ads Analyzer, substituindo o chat webhook atual por uma interface inteligente com múltiplos agentes especializados.

## 📊 Análise da Estrutura Atual

### ✅ Componentes Existentes
- **Estrutura de Agentes**: `src/agents/` com todos os nós e ferramentas
- **Interface LangGraph**: `src/agents/interface.py` (LangGraphChatInterface)
- **Grafo de Agentes**: `src/agents/graphs/agency_graph.py`
- **6 Agentes Especializados**:
  - MessageClassifierAgent (classificação de mensagens)
  - CustomerServiceAgent (coleta de briefing)
  - PlannerAgent (planejamento de campanhas)
  - ExecutorAgent (execução de campanhas)
  - InsightsAgent (análise de dados)
  - SocialMediaAgent (análise de redes sociais)

### ❌ Componentes Faltantes/Incompletos
- Dependências LangChain/LangGraph no requirements.txt
- Configurações OpenAI/LangSmith no settings.py
- Integração no app.py (atualmente usa WebhookChat)
- Métodos de histórico de chat no db_manager
- META_SELECTED_ACCOUNT_ID no MetaAdsAPI
- Métodos de plano de campanha no db_manager

---

## 🗺️ Plano de Implementação - Etapa por Etapa

### **ETAPA 1: Configuração de Dependências**
**Objetivo**: Adicionar todas as bibliotecas necessárias para LangGraph e LangChain

**Ações**:
1. Adicionar ao `requirements.txt`:
   - `langchain>=0.1.0`
   - `langchain-openai>=0.0.5`
   - `langchain-core>=0.1.0`
   - `langgraph>=0.0.20`
   - `langsmith>=0.0.60` (opcional, para tracing)

**Arquivos a modificar**:
- `requirements.txt`

**Validação**: 
- Executar `pip install -r requirements.txt` sem erros

---

### **ETAPA 2: Configurações de Ambiente**
**Objetivo**: Adicionar variáveis de ambiente necessárias para os agentes

**Ações**:
1. Adicionar ao `src/config/settings.py`:
   - `OPENAI_API_KEY` (obrigatório)
   - `LANGSMITH_API_KEY` (opcional)
   - `LANGSMITH_PROJECT` (opcional)
   - `META_SELECTED_ACCOUNT_ID` (opcional, para seleção de conta)

2. Adicionar ao `env.template`:
   - Variáveis com descrições e exemplos

**Arquivos a modificar**:
- `src/config/settings.py`
- `env.template`

**Validação**:
- Settings carrega todas as variáveis corretamente
- Avisos aparecem se variáveis obrigatórias não estiverem configuradas

---

### **ETAPA 3: Ajustes na API Meta Ads**
**Objetivo**: Suportar META_SELECTED_ACCOUNT_ID e garantir compatibilidade

**Ações**:
1. Modificar `MetaAdsAPI.__init__()` para aceitar `selected_account_id` opcional
2. Se fornecido, usar diretamente; caso contrário, buscar automaticamente
3. Atualizar `get_ad_account_id()` para usar o ID selecionado se disponível

**Arquivos a modificar**:
- `src/api/meta_ads_api.py`

**Validação**:
- API funciona com e sem META_SELECTED_ACCOUNT_ID
- Testes de conexão passam

---

### **ETAPA 4: Extensões no Database Manager**
**Objetivo**: Adicionar métodos para suportar histórico de chat e planos de campanha

**Ações**:
1. Adicionar métodos em `db_manager.py`:
   - `save_chat_message()` - Salvar mensagem do chat
   - `get_chat_history()` - Recuperar histórico por thread_id
   - `delete_chat_history()` - Limpar histórico
   - `save_campaign_plan()` - Salvar plano de campanha
   - `get_campaign_plan()` - Recuperar plano por ID
   - `update_campaign_plan()` - Atualizar plano

2. Criar tabelas necessárias:
   - `chat_messages` (thread_id, user_id, message_role, message_content, timestamp)
   - `campaign_plans` (plan_id, user_id, plan_data, status, created_at, updated_at)

**Arquivos a modificar**:
- `src/database/db_manager.py`

**Validação**:
- Métodos funcionam corretamente
- Tabelas criadas automaticamente na inicialização

---

### **ETAPA 5: Integração no app.py - Inicialização**
**Objetivo**: Inicializar LangGraphChatInterface no lugar de WebhookChat

**Ações**:
1. Modificar `init_components()`:
   - Importar `LangGraphChatInterface`
   - Substituir inicialização de `WebhookChat` por `LangGraphChatInterface`
   - Passar `meta_api` e `db_manager` para a interface

2. Manter WebhookChat como fallback opcional (configurável)

**Arquivos a modificar**:
- `app.py` (função `init_components()`)

**Validação**:
- Interface inicializa sem erros
- Componentes disponíveis no dicionário retornado

---

### **ETAPA 6: Integração no app.py - Página de Chat**
**Objetivo**: Substituir WebhookChat por LangGraphChatInterface na página de chat

**Ações**:
1. Modificar `show_chat_assistant()`:
   - Usar `components['langgraph_chat']` ao invés de `components['webhook_chat']`
   - Criar `session_info` com dados do usuário autenticado
   - Gerenciar `thread_id` por sessão do Streamlit
   - Exibir histórico do banco de dados
   - Adicionar indicador visual de qual agente está processando

2. Adicionar funcionalidades:
   - Botão para limpar histórico
   - Exibição de status do agente atual
   - Feedback visual durante processamento

**Arquivos a modificar**:
- `app.py` (função `show_chat_assistant()`)

**Validação**:
- Chat funciona com agentes
- Histórico persiste entre recarregamentos
- Mensagens são salvas no banco

---

### **ETAPA 7: Página de Aprovação de Planos**
**Objetivo**: Criar interface para usuário aprovar/rejeitar planos de campanha

**Ações**:
1. Criar nova função `show_campaign_planner()`:
   - Exibir planos pendentes de aprovação
   - Mostrar detalhes do plano (JSON formatado)
   - Botões "Aprovar" e "Rejeitar"
   - Feedback após aprovação/rejeição

2. Adicionar ao menu de navegação:
   - Opção "Planejador de Campanhas"

3. Integrar com estado dos agentes:
   - Quando PlannerAgent criar plano, salvar no banco
   - Quando usuário aprovar, atualizar `plan_approved` no estado
   - ExecutorAgent executa apenas planos aprovados

**Arquivos a modificar**:
- `app.py` (nova função + menu)

**Validação**:
- Planos aparecem na interface
- Aprovação/rejeição funciona
- ExecutorAgent recebe aprovação corretamente

---

### **ETAPA 8: Integração com Dashboard e Campanhas**
**Objetivo**: Permitir que agentes acessem dados do dashboard

**Ações**:
1. Passar `campaigns_data` para o estado inicial dos agentes quando relevante
2. Permitir que InsightsAgent acesse dados de campanhas existentes
3. Adicionar contexto de campanhas selecionadas nas mensagens

**Arquivos a modificar**:
- `app.py` (função `show_chat_assistant()`)
- `src/agents/interface.py` (método `send_message()`)

**Validação**:
- Agentes têm acesso aos dados de campanhas
- InsightsAgent pode analisar campanhas específicas

---

### **ETAPA 9: Tratamento de Erros e Fallbacks**
**Objetivo**: Garantir robustez e fallback quando agentes falharem

**Ações**:
1. Adicionar try/except em `LangGraphChatInterface.send_message()`
2. Fallback para WebhookChat se LangGraph falhar
3. Mensagens de erro amigáveis ao usuário
4. Logging detalhado de erros

**Arquivos a modificar**:
- `src/agents/interface.py`
- `app.py` (função `show_chat_assistant()`)

**Validação**:
- Erros são tratados graciosamente
- Usuário recebe feedback claro
- Sistema não quebra em caso de falha

---

### **ETAPA 10: Configurações de Agentes na UI**
**Objetivo**: Adicionar aba de configurações para agentes

**Ações**:
1. Adicionar nova aba "Agentes" em `show_settings()`:
   - Status da conexão OpenAI
   - Status do LangSmith (se configurado)
   - Teste de conexão com agentes
   - Configuração de modelo LLM (se aplicável)
   - Visualização do grafo de agentes

**Arquivos a modificar**:
- `app.py` (função `show_settings()`)

**Validação**:
- Configurações são exibidas corretamente
- Testes de conexão funcionam

---

### **ETAPA 11: Limpeza e Organização**
**Objetivo**: Remover arquivos duplicados e organizar código

**Ações**:
1. Remover `executor_agent.py` da raiz (duplicado)
2. Verificar se `debug_campaigns.py` e `langgraph_app.py` devem ficar na raiz ou em scripts/
3. Atualizar imports se necessário
4. Adicionar documentação nos arquivos principais

**Arquivos a modificar**:
- Remover `executor_agent.py` da raiz
- Mover arquivos de debug para `scripts/` se apropriado

**Validação**:
- Não há arquivos duplicados
- Imports funcionam corretamente
- Estrutura está organizada

---

### **ETAPA 12: Testes e Validação Final**
**Objetivo**: Garantir que tudo funciona end-to-end

**Ações**:
1. Testar fluxo completo:
   - Mensagem do usuário → Classificador → Agente apropriado → Resposta
2. Testar criação de campanha:
   - Briefing → Planner → Aprovação → Executor → Campanha criada
3. Testar análise de campanhas:
   - Pergunta sobre campanha → InsightsAgent → Análise retornada
4. Testar histórico:
   - Mensagens salvas e recuperadas corretamente

**Validação**:
- Todos os fluxos funcionam
- Dados persistem corretamente
- Interface é responsiva e intuitiva

---

## 📝 Resumo das Modificações por Arquivo

### Arquivos a Criar
- Nenhum (tudo já existe)

### Arquivos a Modificar
1. `requirements.txt` - Adicionar dependências LangChain
2. `src/config/settings.py` - Adicionar configurações OpenAI/LangSmith
3. `env.template` - Adicionar variáveis de ambiente
4. `src/api/meta_ads_api.py` - Suportar META_SELECTED_ACCOUNT_ID
5. `src/database/db_manager.py` - Adicionar métodos de chat e planos
6. `app.py` - Integrar LangGraphChatInterface
7. `src/agents/interface.py` - Ajustes se necessário

### Arquivos a Remover/Mover
1. `executor_agent.py` (raiz) - Remover (duplicado)
2. `debug_campaigns.py` - Mover para `scripts/` (opcional)
3. `langgraph_app.py` - Manter na raiz (para LangGraph Studio)

---

## ⚠️ Pontos de Atenção

1. **Compatibilidade**: Manter WebhookChat como opção de fallback
2. **Performance**: Agentes podem ser lentos, adicionar indicadores de loading
3. **Custos**: OpenAI API tem custos, monitorar uso
4. **Segurança**: Não expor API keys no frontend
5. **Histórico**: Implementar limpeza automática de histórico antigo
6. **Thread Management**: Gerenciar múltiplas conversas por usuário

---

## 🚀 Ordem de Execução Recomendada

1. **Etapa 1** → Dependências (base para tudo)
2. **Etapa 2** → Configurações (necessário para agentes funcionarem)
3. **Etapa 3** → API Meta (garantir compatibilidade)
4. **Etapa 4** → Database (necessário para histórico)
5. **Etapa 5** → Inicialização (preparar componentes)
6. **Etapa 6** → Chat UI (funcionalidade principal)
7. **Etapa 7** → Aprovação de Planos (funcionalidade avançada)
8. **Etapa 8** → Integração Dashboard (melhorias)
9. **Etapa 9** → Tratamento de Erros (robustez)
10. **Etapa 10** → Configurações UI (completude)
11. **Etapa 11** → Limpeza (organização)
12. **Etapa 12** → Testes (validação)

---

## ✅ Critérios de Sucesso

- [ ] Chat funciona com agentes LangGraph
- [ ] Histórico de conversas persiste no banco
- [ ] Planos de campanha podem ser aprovados/rejeitados
- [ ] Agentes conseguem criar campanhas via API
- [ ] Fallback para webhook funciona se agentes falharem
- [ ] Interface é intuitiva e responsiva
- [ ] Erros são tratados graciosamente
- [ ] Configurações são acessíveis na UI

