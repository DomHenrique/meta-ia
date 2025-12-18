"""
Configuração centralizada de logging e debug para o sistema de agentes.
Melhora rastreabilidade e facilita debugging.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import json


class AgentLogger:
    """Logger centralizado para o sistema de agentes com suporte a diferentes níveis."""
    
    _instance: Optional['AgentLogger'] = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._initialized = True
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        
        # Criar loggers separados para diferentes componentes
        self.agent_logger = self._setup_logger("agents", "agents.log")
        self.graph_logger = self._setup_logger("graph", "graph.log")
        self.state_logger = self._setup_logger("state", "state.log")
        self.api_logger = self._setup_logger("api", "api.log")
        self.error_logger = self._setup_logger("errors", "errors.log", level=logging.ERROR)
    
    def _setup_logger(
        self, 
        name: str, 
        filename: str, 
        level: int = logging.INFO
    ) -> logging.Logger:
        """Configura um logger individual."""
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # Evitar duplicação de handlers
        if logger.handlers:
            return logger
        
        # Handler para arquivo
        file_handler = logging.FileHandler(
            self.log_dir / filename,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        
        # Handler para console (apenas WARNING e acima)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.WARNING)
        
        # Formato detalhado
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def log_agent_execution(
        self, 
        agent_name: str, 
        action: str, 
        details: dict = None
    ):
        """Log de execução de agente."""
        message = f"[{agent_name}] {action}"
        if details:
            message += f" | {json.dumps(details, ensure_ascii=False)}"
        self.agent_logger.info(message)
    
    def log_state_change(
        self, 
        state_key: str, 
        old_value: any, 
        new_value: any
    ):
        """Log de mudanças de estado."""
        self.state_logger.info(
            f"State change: {state_key} | "
            f"Old: {old_value} | New: {new_value}"
        )
    
    def log_graph_transition(
        self, 
        from_node: str, 
        to_node: str, 
        condition: str = None
    ):
        """Log de transições no grafo."""
        message = f"Transition: {from_node} -> {to_node}"
        if condition:
            message += f" | Condition: {condition}"
        self.graph_logger.info(message)
    
    def log_api_call(
        self, 
        endpoint: str, 
        method: str, 
        status_code: int = None,
        duration_ms: float = None
    ):
        """Log de chamadas à API."""
        message = f"{method} {endpoint}"
        if status_code:
            message += f" | Status: {status_code}"
        if duration_ms:
            message += f" | Duration: {duration_ms:.2f}ms"
        self.api_logger.info(message)
    
    def log_error(
        self, 
        error: Exception, 
        context: dict = None,
        agent_name: str = None
    ):
        """Log de erros com contexto."""
        message = f"Error: {type(error).__name__}: {str(error)}"
        if agent_name:
            message = f"[{agent_name}] {message}"
        if context:
            message += f" | Context: {json.dumps(context, ensure_ascii=False)}"
        
        self.error_logger.error(message, exc_info=True)
    
    def log_validation(
        self,
        validation_type: str,
        is_valid: bool,
        checks_passed: list = None,
        checks_failed: list = None
    ):
        """Log de validações."""
        status = "✅ PASSED" if is_valid else "❌ FAILED"
        message = f"Validation [{validation_type}]: {status}"
        
        if checks_passed:
            message += f" | Passed: {len(checks_passed)}"
        if checks_failed:
            message += f" | Failed: {len(checks_failed)}"
            
        level = logging.INFO if is_valid else logging.WARNING
        self.agent_logger.log(level, message)
    
    def log_checkpoint(
        self,
        checkpoint_id: str,
        completed_resources: dict,
        pending_steps: list
    ):
        """Log de checkpoints."""
        self.state_logger.info(
            f"Checkpoint created: {checkpoint_id} | "
            f"Completed: {list(completed_resources.keys())} | "
            f"Pending: {pending_steps}"
        )
    
    def log_cache_hit(self, cache_key: str):
        """Log de cache hit."""
        self.agent_logger.debug(f"Cache HIT: {cache_key}")
    
    def log_cache_miss(self, cache_key: str):
        """Log de cache miss."""
        self.agent_logger.debug(f"Cache MISS: {cache_key}")


# Singleton global
logger = AgentLogger()


def log_agent_decorator(agent_name: str):
    """Decorator para logar execução de métodos de agentes."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger.log_agent_execution(
                agent_name,
                f"Executing {func.__name__}",
                {"args_count": len(args), "kwargs": list(kwargs.keys())}
            )
            try:
                result = func(*args, **kwargs)
                logger.log_agent_execution(
                    agent_name,
                    f"Completed {func.__name__}",
                    {"success": True}
                )
                return result
            except Exception as e:
                logger.log_error(e, agent_name=agent_name)
                raise
        return wrapper
    return decorator
