# Meta IA Analyzer

O Meta IA Analyzer é uma plataforma completa para análise e gerenciamento de campanhas de marketing digital, com foco em Meta Ads (Facebook, Instagram). A plataforma é composta por dois componentes principais:

1.  **Dashboard Interativo (Streamlit)**: Uma aplicação web para visualização de métricas, análise de performance de campanhas e interação com agentes de IA para otimização e criação de novas campanhas.
2.  **Servidor de Webhook (FastAPI)**: Um serviço para receber e processar webhooks de serviços de terceiros, como a AssemblyAI para transcrição de áudio de vídeos de campanhas.

## Stack Tecnológica

*   **Backend**: Python 3.11+
*   **Frontend (Dashboard)**: Streamlit
*   **Servidor de Webhook**: FastAPI
*   **Processamento de Dados**: Pandas, NumPy
*   **Banco de Dados**: PostgreSQL
*   **Análise de IA**: LangChain, OpenAI
*   **Transcrição de Áudio**: AssemblyAI

## Instalação

1.  **Clone o repositório:**
    ```bash
    git clone <URL_DO_REPOSITORIO>
    cd meta-ia-analyzer
    ```

2.  **Crie e ative um ambiente virtual:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    ```

3.  **Instale as dependências:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure as variáveis de ambiente:**

    Copie o arquivo `env.template` para `.env` e preencha com suas credenciais:

    ```bash
    cp env.template .env
    ```

    Edite o arquivo `.env` com as seguintes informações:

    ```ini
    # Banco de Dados
    DATABASE_URL=postgresql://user:password@host:port/database

    # APIs
    OPENAI_API_KEY="sk-..."
    META_ACCESS_TOKEN="..."
    META_SELECTED_ACCOUNT_ID="act_..."
    ASSEMBLYAI_API_KEY="..."

    # Webhook (opcional)
    ASSEMBLYAI_WEBHOOK_URL="http://seu-dominio/webhook/assemblyai"
    ```

## Execução

A aplicação possui dois pontos de entrada que podem ser executados separadamente.

### 1. Dashboard Interativo (Streamlit)

Para iniciar o dashboard principal:

```bash
streamlit run app.py
```

A aplicação estará disponível em `http://localhost:8501`.

### 2. Servidor de Webhook (FastAPI)

Para iniciar o servidor que recebe os webhooks da AssemblyAI:

```bash
uvicorn webhook_server:app --host 0.0.0.0 --port 8000
```

Este servidor ficará disponível em `http://localhost:8000` e o endpoint para o webhook será `http://localhost:8000/webhook/assemblyai`.

## Estrutura do Projeto

```
/
├── app.py                  # Aplicação principal (Streamlit)
├── webhook_server.py       # Servidor de Webhook (FastAPI)
├── requirements.txt        # Dependências do projeto
├── env.template            # Template para variáveis de ambiente
├── README.md               # Este arquivo
└── src/
    ├── agents/             # Agentes de IA (LangGraph)
    ├── api/                # Clientes de API (Meta, etc.)
    ├── auth/               # Autenticação (JWT)
    ├── chat/               # Lógica de chat
    ├── config/             # Configurações da aplicação
    ├── database/           # Gerenciamento de banco de dados
    ├── services/           # Serviços (AssemblyAI, etc.)
    ├── storage/            # Armazenamento de arquivos (MinIO)
    └── utils/              # Utilitários e processadores de dados
```