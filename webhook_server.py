"""
Servidor webhook para receber notificações da AssemblyAI
Execute este script separadamente para receber webhooks da AssemblyAI

Uso:
    python webhook_server.py

Ou com uvicorn:
    uvicorn webhook_server:app --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import json
import logging
from typing import Dict, Any
import os
from dotenv import load_dotenv
from pathlib import Path

# Carregar variáveis de ambiente
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Importar componentes
from src.config.settings import Settings
from src.database.db_manager import DatabaseManager
from src.services.assemblyai_webhook_handler import AssemblyAIWebhookHandler

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Criar aplicação FastAPI
app = FastAPI(
    title="AssemblyAI Webhook Server",
    description="Servidor para receber webhooks da AssemblyAI",
    version="1.0.0"
)

# Inicializar componentes
settings = Settings()
db_manager = DatabaseManager(settings.DATABASE_URL)
webhook_handler = AssemblyAIWebhookHandler(db_manager)


@app.get("/")
async def root():
    """Endpoint raiz"""
    return {
        "message": "AssemblyAI Webhook Server",
        "status": "running",
        "endpoints": {
            "webhook": "/webhook/assemblyai",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Testar conexão com banco
        db_connected = db_manager.test_connection()
        
        return {
            "status": "healthy" if db_connected else "degraded",
            "database": "connected" if db_connected else "disconnected",
            "assemblyai_configured": bool(settings.ASSEMBLYAI_API_KEY)
        }
    except Exception as e:
        logger.error(f"Erro no health check: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@app.post("/webhook/assemblyai")
async def assemblyai_webhook(request: Request):
    """
    Endpoint para receber webhooks da AssemblyAI
    
    Este endpoint processa as notificações da AssemblyAI quando uma
    transcrição é concluída ou ocorre um erro.
    
    Suporta autenticação via header X-Webhook-Signature se ASSEMBLYAI_WEBHOOK_SECRET estiver configurado.
    """
    try:
        # Obter corpo da requisição
        body = await request.body()
        
        # Obter assinatura do header (se presente)
        signature = request.headers.get("X-Webhook-Signature") or request.headers.get("X-Signature")
        
        # Processar webhook com verificação de assinatura
        result = webhook_handler.handle_webhook_request(body, signature)
        
        logger.info(f"Webhook processado: {result.get('transcript_id', 'unknown')}")
        
        if result.get('success'):
            logger.info(f"Webhook processado com sucesso: {result.get('transcript_id')}")
            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "message": "Webhook processado com sucesso",
                    "data": result
                }
            )
        else:
            logger.warning(f"Erro ao processar webhook: {result.get('error')}")
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": result.get('error', 'Erro desconhecido'),
                    "data": result
                }
            )
    
    except Exception as e:
        logger.error(f"Erro ao processar webhook: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Erro interno: {str(e)}"
            }
        )


@app.post("/webhook/assemblyai/test")
async def test_webhook():
    """
    Endpoint de teste para simular um webhook da AssemblyAI
    Útil para testar o processamento localmente
    """
    test_data = {
        "transcript_id": "test_transcript_123",
        "status": "completed",
        "text": "Esta é uma transcrição de teste.",
        "confidence": 0.95,
        "audio_duration": 10.5,
        "creative_id": "test_creative_123"  # Para teste
    }
    
    result = webhook_handler.process_webhook(test_data)
    
    return JSONResponse(
        status_code=200,
        content={
            "status": "test_completed",
            "result": result
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("WEBHOOK_PORT", 8000))
    host = os.getenv("WEBHOOK_HOST", "0.0.0.0")
    
    logger.info(f"Iniciando servidor webhook em http://{host}:{port}")
    logger.info(f"Endpoint do webhook: http://{host}:{port}/webhook/assemblyai")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )

