# Meta Ads Analyzer 📊

Uma aplicação web completa para visualização e análise de campanhas Meta Ads (Facebook/Instagram), desenvolvida com Python e Streamlit.

## 🚀 Funcionalidades

- **Dashboard Interativo**: Visualização em tempo real de métricas de campanhas
- **Análise Detalhada**: Insights profundos sobre performance e audiência
- **Chat Assistant**: Integração via webhook com n8n para análise automatizada
- **Autenticação JWT**: Sistema seguro de login
- **Banco PostgreSQL**: Armazenamento persistente de dados
- **Exportação de Dados**: Relatórios em CSV e visualizações

## 🛠️ Stack Tecnológica

- **Backend**: Python 3.11+
- **Frontend**: Streamlit
- **Processamento**: NumPy, Pandas
- **Visualização**: Plotly, Matplotlib
- **Banco de Dados**: PostgreSQL
- **Autenticação**: JWT (PyJWT)
- **APIs**: requests/httpx

## 📋 Pré-requisitos

- Python 3.11 ou superior
- PostgreSQL 12+
- Conta Meta Developer (para API)
- n8n (opcional, para chat)

## 🔧 Instalação

### 1. Clone o repositório
\`\`\`bash
git clone <repository-url>
cd meta-ads-analyzer
\`\`\`

### 2. Crie ambiente virtual
\`\`\`bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
\`\`\`

### 3. Instale dependências
\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 4. Configure variáveis de ambiente
Crie um arquivo `.env` na raiz do projeto:

\`\`\`env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/meta_ads_db

# Meta API
META_ACCESS_TOKEN=your_meta_access_token
META_APP_ID=your_app_id
META_APP_SECRET=your_app_secret

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key

# Webhook (opcional)
WEBHOOK_URL=https://your-n8n-instance.com/webhook/meta-ads

# Debug
DEBUG=True
\`\`\`

### 5. Configure o banco de dados
\`\`\`bash
# Criar banco PostgreSQL
createdb meta_ads_db

# As tabelas serão criadas automaticamente na primeira execução
\`\`\`

## 🚀 Execução

### Desenvolvimento
\`\`\`bash
streamlit run app.py
\`\`\`

### Produção
\`\`\`bash
# Usando gunicorn (requer configuração adicional)
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app:app
\`\`\`

A aplicação estará disponível em `http://localhost:8501`

## 📁 Estrutura do Projeto

\`\`\`
meta-ads-analyzer/
├── app.py                 # Aplicação principal Streamlit
├── requirements.txt       # Dependências Python
├── README.md             # Este arquivo
├── .env                  # Variáveis de ambiente (criar)
└── src/
    ├── __init__.py
    ├── config/
    │   ├── __init__.py
    │   └── settings.py    # Configurações da aplicação
    ├── auth/
    │   ├── __init__.py
    │   └── jwt_auth.py    # Sistema de autenticação
    ├── database/
    │   ├── __init__.py
    │   └── db_manager.py  # Gerenciador PostgreSQL
    ├── api/
    │   ├── __init__.py
    │   └── meta_ads_api.py # Cliente Meta Ads API
    ├── chat/
    │   ├── __init__.py
    │   └── webhook_chat.py # Integração webhook/n8n
    └── utils/
        ├── __init__.py
        └── data_processor.py # Processamento de dados
\`\`\`

## 🔐 Autenticação

### Usuários Demo
- **Admin**: `admin` / `admin123`
- **User**: `user` / `user123`

### Produção
Modifique `src/auth/jwt_auth.py` para integrar com seu sistema de usuários.

## 🔌 Configuração da API Meta

1. Acesse [Meta for Developers](https://developers.facebook.com/)
2. Crie uma nova aplicação
3. Configure as permissões necessárias:
   - `ads_read`
   - `ads_management`
   - `business_management`
4. Obtenha o Access Token
5. Configure no arquivo `.env`

## 🤖 Integração com n8n

### Configuração do Webhook
1. Crie um workflow no n8n
2. Adicione um nó "Webhook"
3. Configure a URL do webhook
4. Adicione lógica de processamento (OpenAI, análise, etc.)
5. Configure a URL no arquivo `.env`

### Exemplo de Payload
\`\`\`json
{
  "message": "Analise a performance desta campanha",
  "timestamp": 1234567890,
  "context": {
    "type": "campaign_analysis",
    "campaign_data": {...}
  },
  "source": "meta_ads_analyzer"
}
\`\`\`

## 📊 Uso da Aplicação

### 1. Login
- Acesse a aplicação
- Use credenciais demo ou configure suas próprias

### 2. Dashboard
- Visualize métricas gerais
- Analise gráficos de performance
- Monitore KPIs principais

### 3. Campanhas
- Liste todas as campanhas
- Aplique filtros por status, objetivo, período
- Visualize métricas detalhadas

### 4. Análise Detalhada
- Selecione campanha específica
- Analise performance temporal
- Visualize insights de audiência

### 5. Chat Assistant
- Faça perguntas sobre campanhas
- Obtenha insights automatizados
- Integração com n8n/AI

## 🧪 Testes

\`\`\`bash
# Executar testes
pytest

# Com cobertura
pytest --cov=src

# Testes específicos
pytest tests/test_api.py
\`\`\`

## 📈 Monitoramento

### Logs
Os logs são salvos automaticamente e incluem:
- Requisições API
- Operações de banco
- Erros e exceções
- Atividades de usuário

### Métricas
- Performance de campanhas
- Uso da aplicação
- Erros de API
- Tempo de resposta

## 🔧 Troubleshooting

### Problemas Comuns

**Erro de conexão com PostgreSQL**
\`\`\`bash
# Verificar se PostgreSQL está rodando
sudo systemctl status postgresql

# Verificar conexão
psql -h localhost -U user -d meta_ads_db
\`\`\`

**Erro na API Meta**
- Verificar Access Token válido
- Confirmar permissões da aplicação
- Verificar rate limits

**Webhook não funciona**
- Testar URL manualmente
- Verificar configuração n8n
- Checar logs de erro

## 🚀 Deploy

### Heroku
\`\`\`bash
# Instalar Heroku CLI
# Criar Procfile
echo "web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0" > Procfile

# Deploy
heroku create meta-ads-analyzer
heroku addons:create heroku-postgresql:hobby-dev
heroku config:set META_ACCESS_TOKEN=your_token
git push heroku main
\`\`\`

### Docker
\`\`\`dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
\`\`\`

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para detalhes.

## 📞 Suporte

- **Email**: suporte@meta-ads-analyzer.com
- **Issues**: [GitHub Issues](https://github.com/user/meta-ads-analyzer/issues)
- **Documentação**: [Wiki do Projeto](https://github.com/user/meta-ads-analyzer/wiki)

## 🎯 Roadmap

- [ ] Integração com Google Ads
- [ ] Dashboard mobile responsivo
- [ ] Alertas automáticos
- [ ] Relatórios PDF
- [ ] API REST própria
- [ ] Integração com Slack/Teams
- [ ] Machine Learning para previsões
- [ ] Multi-tenancy

---

**Desenvolvido com ❤️ usando Python e Streamlit**
\`\`\`

```python file="scripts/setup_database.py"
"""
Script para configuração inicial do banco de dados
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.db_manager import DatabaseManager
from src.config.settings import Settings

def setup_database():
    """Configura banco de dados inicial"""
    print("🔧 Configurando banco de dados...")
    
    settings = Settings()
    db_manager = DatabaseManager(settings.DATABASE_URL)
    
    # Testar conexão
    if not db_manager.test_connection():
        print("❌ Erro na conexão com PostgreSQL")
        print("Verifique se o PostgreSQL está rodando e as credenciais estão corretas")
        return False
    
    print("✅ Conexão com PostgreSQL estabelecida")
    
    # Criar tabelas
    if db_manager.create_tables():
        print("✅ Tabelas criadas com sucesso")
    else:
        print("❌ Erro ao criar tabelas")
        return False
    
    # Inserir dados de exemplo
    print("📊 Inserindo dados de exemplo...")
    
    # Campanhas de exemplo
    sample_campaigns = [
        {
            'id': 'demo_campaign_1',
            'name': 'Campanha Demo - Verão 2024',
            'status': 'ACTIVE',
            'objective': 'CONVERSIONS',
            'created_time': '2024-01-15 10:00:00'
        },
        {
            'id': 'demo_campaign_2',
            'name': 'Campanha Demo - Black Friday',
            'status': 'PAUSED',
            'objective': 'TRAFFIC',
            'created_time': '2024-01-10 14:30:00'
        }
    ]
    
    for campaign in sample_campaigns:
        if db_manager.insert_campaign(campaign):
            print(f"✅ Campanha '{campaign['name']}' inserida")
        else:
            print(f"❌ Erro ao inserir campanha '{campaign['name']}'")
    
    # Métricas de exemplo
    sample_metrics = [
        {
            'campaign_id': 'demo_campaign_1',
            'date_start': '2024-01-15',
            'date_stop': '2024-01-15',
            'impressions': 15000,
            'clicks': 450,
            'spend': 125.50,
            'reach': 12000,
            'ctr': 0.03,
            'cpc': 0.28,
            'cpm': 8.37
        },
        {
            'campaign_id': 'demo_campaign_2',
            'date_start': '2024-01-10',
            'date_stop': '2024-01-10',
            'impressions': 8500,
            'clicks': 210,
            'spend': 89.30,
            'reach': 7200,
            'ctr': 0.025,
            'cpc': 0.43,
            'cpm': 10.51
        }
    ]
    
    for metrics in sample_metrics:
        if db_manager.insert_campaign_metrics(metrics):
            print(f"✅ Métricas para campanha '{metrics['campaign_id']}' inseridas")
        else:
            print(f"❌ Erro ao inserir métricas para campanha '{metrics['campaign_id']}'")
    
    print("\n🎉 Configuração do banco de dados concluída!")
    print("Você pode agora executar a aplicação com: streamlit run app.py")
    
    db_manager.disconnect()
    return True

if __name__ == "__main__":
    setup_database()
