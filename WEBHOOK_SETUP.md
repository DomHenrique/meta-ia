# 📡 Configuração do Webhook AssemblyAI

Este documento explica como configurar e usar o servidor de webhook para receber notificações da AssemblyAI quando uma transcrição de vídeo é concluída.

## 🎯 Visão Geral

Quando um vídeo é enviado para transcrição na AssemblyAI, o sistema pode receber uma notificação via webhook quando a transcrição estiver pronta. O webhook handler processa automaticamente essa notificação e salva os dados no banco de dados.

## 🚀 Configuração Rápida

### 1. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar Variáveis de Ambiente

Adicione ao arquivo `.env`:

```env
ASSEMBLYAI_API_KEY=sua-chave-api-aqui
ASSEMBLYAI_WEBHOOK_URL=https://seu-dominio.com/webhook/assemblyai
```

### 3. Iniciar o Servidor Webhook

**Opção A: Executar diretamente**

```bash
python webhook_server.py
```

**Opção B: Usar uvicorn**

```bash
uvicorn webhook_server:app --host 0.0.0.0 --port 8000
```

O servidor estará disponível em: `http://localhost:8000`

## 🌐 Expor o Webhook Publicamente

### Usando ngrok (Desenvolvimento Local)

1. Instale o ngrok: https://ngrok.com/download

2. Execute o servidor webhook:
   ```bash
   python webhook_server.py
   ```

3. Em outro terminal, execute o ngrok:
   ```bash
   ngrok http 8000
   ```

4. Copie a URL HTTPS fornecida pelo ngrok (ex: `https://abc123.ngrok.io`)

5. Configure no `.env`:
   ```env
   ASSEMBLYAI_WEBHOOK_URL=https://abc123.ngrok.io/webhook/assemblyai
   ```

### Usando webhook.site (Testes)

1. Acesse https://webhook.site

2. Copie a URL única gerada

3. Configure no `.env`:
   ```env
   ASSEMBLYAI_WEBHOOK_URL=https://webhook.site/seu-id-unico
   ```

**Nota:** webhook.site é apenas para testes. Para produção, use um servidor próprio.

## 📋 Endpoints Disponíveis

### POST `/webhook/assemblyai`
Endpoint principal para receber webhooks da AssemblyAI.

**Exemplo de requisição:**
```json
{
  "transcript_id": "abc123",
  "status": "completed",
  "text": "Texto transcrito aqui...",
  "confidence": 0.95,
  "audio_duration": 120.5
}
```

**Resposta de sucesso:**
```json
{
  "status": "success",
  "message": "Webhook processado com sucesso",
  "data": {
    "success": true,
    "creative_id": "uuid-do-criativo",
    "transcript_id": "abc123",
    "status": "completed"
  }
}
```

### GET `/health`
Verifica o status do servidor e conexões.

### POST `/webhook/assemblyai/test`
Endpoint de teste para simular um webhook.

## 🔍 Como Funciona

1. **Upload de Vídeo**: Quando um vídeo é enviado, o sistema:
   - Faz upload para MinIO
   - Salva informações no banco como criativo
   - Submete para transcrição na AssemblyAI
   - Inclui `creative_id` nos metadados do webhook

2. **Processamento**: A AssemblyAI processa o vídeo em segundo plano

3. **Webhook**: Quando concluído, a AssemblyAI envia POST para a URL configurada

4. **Processamento do Webhook**: O handler:
   - Extrai `transcript_id` e `creative_id`
   - Processa o texto transcrito
   - Atualiza o criativo no banco de dados
   - Salva transcrição, confiança e metadados

## 🧪 Testando

### Teste Manual via Interface

1. Acesse **Configurações** → **AssemblyAI**
2. Role até "Processar Webhook Manualmente"
3. Cole um JSON de exemplo:
   ```json
   {
     "transcript_id": "test_123",
     "status": "completed",
     "text": "Esta é uma transcrição de teste",
     "confidence": 0.95,
     "creative_id": "seu-creative-id-aqui"
   }
   ```
4. Clique em "Processar Webhook"

### Teste via cURL

```bash
curl -X POST http://localhost:8000/webhook/assemblyai \
  -H "Content-Type: application/json" \
  -d '{
    "transcript_id": "test_123",
    "status": "completed",
    "text": "Transcrição de teste",
    "confidence": 0.95,
    "creative_id": "test_creative_123"
  }'
```

## 📊 Verificando Resultados

Após processar um webhook, você pode verificar:

1. **No Banco de Dados**: A tabela `creatives` terá:
   - `transcript_id`: ID da transcrição
   - `transcript_text`: Texto transcrito
   - `transcript_status`: Status (completed, error, processing)
   - `transcript_confidence`: Confiança da transcrição
   - `status`: Status geral do criativo

2. **Na Interface**: Acesse **Configurações** → **AssemblyAI** para ver estatísticas

## ⚠️ Troubleshooting

### Webhook não está sendo recebido

1. Verifique se o servidor está rodando
2. Confirme que a URL está acessível publicamente (use ngrok)
3. Verifique os logs do servidor
4. Teste o endpoint `/health`

### Erro "Creative não encontrado"

- O `creative_id` deve estar nos metadados do webhook
- Ou o `transcript_id` deve existir na tabela `creatives`

### Erro de conexão com banco

- Verifique `DATABASE_URL` no `.env`
- Confirme que o PostgreSQL está rodando
- Teste a conexão em **Configurações** → **Banco de Dados**

## 🔒 Segurança

Para produção, considere:

1. **Autenticação**: Adicione verificação de token/assinatura
2. **HTTPS**: Use sempre HTTPS em produção
3. **Rate Limiting**: Implemente rate limiting
4. **Validação**: Valide sempre os dados recebidos

## 📚 Referências

- [Documentação AssemblyAI Webhooks](https://www.assemblyai.com/docs/deployment/webhooks)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [ngrok Documentation](https://ngrok.com/docs)

