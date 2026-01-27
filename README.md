# Meta Ads Analyzer 📊🤖

Aplicação de análise inteligente para campanhas do Meta Ads (Facebook & Instagram), potencializada por Inteligência Artificial para gerar insights acionáveis e otimizar resultados.

## 🚀 Funcionalidades

- **Dashboard Interativo**: Visualização em tempo real de métricas principais (CTR, CPC, CPM, ROI).
- **Assistente de IA (Chatbot)**: Converse com seus dados usando agentes inteligentes (LangGraph) para obter insights profundos.
- **Análise Detalhada**: Drill-down em campanhas, conjuntos de anúncios e anúncios individuais.
- **Gestão de Contas**: Suporte a múltiplas contas de anúncio.
- **Segurança**: Sistema robusto de autenticação e gestão de usuários.

## 🛠️ Tecnologias Utilizadas

- **Frontend**: Streamlit (Interface de dados rápida e interativa)
- **Backend**: Python 3.10+
- **IA & Agentes**: LangChain, LangGraph, OpenAI GPT-4
- **Dados**: Meta Graph API (Facebook Marketing API)
- **Banco de Dados**: PostgreSQL (via Supabase)
- **Autenticação**: JWT (JSON Web Tokens)

## 📋 Pré-requisitos

Antes de começar, certifique-se de ter:

1.  **Python 3.10** ou superior instalado.
2.  Uma conta no **Meta Developers** com um App criado e acesso à Marketing API.
3.  Uma chave de API da **OpenAI**.
4.  (Opcional) Uma conta no **Supabase** para banco de dados.

## 🔧 Instalação

1.  **Clone o repositório:**
    ```bash
    git clone https://github.com/DomHenrique/meta-ia.git
    cd meta-ia-analyzer
    ```

2.  **Crie um ambiente virtual:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # Linux/Mac
    # ou
    .venv\Scripts\activate     # Windows
    ```

3.  **Instale as dependências:**
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuração

1.  **Variáveis de Ambiente:**
    Copie o arquivo de exemplo `.env.example` para `.env`:
    ```bash
    cp .env.example .env
    ```

2.  **Preencha o arquivo `.env`** com suas credenciais:
    - `DATABASE_URL`: URL de conexão do PostgreSQL.
    - `META_ACCESS_TOKEN`: Token de acesso da Graph API (User ou System User).
    - `META_APP_ID` & `META_APP_SECRET`: Credenciais do App Meta.
    - `META_SELECTED_ACCOUNT_ID`: ID da conta de anúncios padrão (ex: `act_123456789`).
    - `OPENAI_API_KEY`: Sua chave da OpenAI.
    - `JWT_SECRET_KEY`: Uma string aleatória para segurança dos tokens.

## 🏃‍♂️ Como Usar

1.  **Inicie a aplicação:**
    ```bash
    streamlit run app.py
    ```

2.  **Acesse no navegador:**
    A aplicação abrirá automaticamente em: `http://localhost:8501`

3.  **Primeiro Acesso:**
    - Crie uma conta ou faça login com as credenciais configuradas.
    - Navegue pelo menu lateral para acessar o Dashboard ou o Chat Assistant.

## 📂 Estrutura do Projeto

- `src/agents/`: Lógica dos agentes de IA e LangGraph.
- `src/api/`: Integração com a API do Meta Ads.
- `src/dashboard/`: Páginas e componentes da interface Streamlit.
- `src/auth/`: Gestão de usuários e autenticação.
- `src/config/`: Configurações globais (`settings.py`).
- `src/database/`: Gerenciamento de conexões com o banco de dados.

## 🤝 Contribuição

Contribuições são bem-vindas! Sinta-se à vontade para abrir issues ou enviar pull requests.

---
**Desenvolvido por Henrique Carvalho**
