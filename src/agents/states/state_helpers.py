"""
Utilitários para trabalhar com os novos estados de validação, progresso e checkpoint.
"""

import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional


class ValidationHelper:
    """Helper para criar e gerenciar estados de validação."""
    
    @staticmethod
    def create_validation_status(
        is_valid: bool,
        checks_passed: List[str],
        checks_failed: List[str],
        warnings: Optional[List[str]] = None,
        can_proceed: Optional[bool] = None
    ) -> Dict[str, Any]:
        """
        Cria um dicionário de validation_status.
        
        Args:
            is_valid: Se a validação passou
            checks_passed: Lista de verificações que passaram
            checks_failed: Lista de verificações que falharam
            warnings: Lista de avisos (opcional)
            can_proceed: Se pode prosseguir (default: is_valid)
        
        Returns:
            Dicionário formatado para validation_status
        """
        return {
            "is_valid": is_valid,
            "checks_passed": checks_passed,
            "checks_failed": checks_failed,
            "warnings": warnings or [],
            "can_proceed": can_proceed if can_proceed is not None else is_valid
        }
    
    @staticmethod
    def create_prerequisites_check(
        account_active: bool = True,
        budget_available: float = 0.0,
        permissions_ok: bool = True,
        api_limits_ok: bool = True,
        missing_requirements: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Cria um dicionário de prerequisites_check.
        
        Returns:
            Dicionário formatado para prerequisites_check
        """
        return {
            "account_active": account_active,
            "budget_available": budget_available,
            "permissions_ok": permissions_ok,
            "api_limits_ok": api_limits_ok,
            "missing_requirements": missing_requirements or []
        }


class ProgressHelper:
    """Helper para criar e gerenciar estados de progresso."""
    
    @staticmethod
    def create_progress(
        current_step: str,
        total_steps: int,
        completed_steps: int,
        current_action: str,
        estimated_time_remaining: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Cria um dicionário de execution_progress.
        
        Args:
            current_step: Nome do passo atual
            total_steps: Total de passos
            completed_steps: Passos completados
            current_action: Ação atual sendo executada
            estimated_time_remaining: Tempo estimado em segundos (opcional)
        
        Returns:
            Dicionário formatado para execution_progress
        """
        percentage = (completed_steps / total_steps * 100) if total_steps > 0 else 0
        
        return {
            "current_step": current_step,
            "total_steps": total_steps,
            "completed_steps": completed_steps,
            "percentage": round(percentage, 2),
            "estimated_time_remaining": estimated_time_remaining,
            "current_action": current_action
        }
    
    @staticmethod
    def update_progress(
        current_progress: Dict[str, Any],
        completed_steps: Optional[int] = None,
        current_step: Optional[str] = None,
        current_action: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Atualiza um progresso existente.
        
        Args:
            current_progress: Progresso atual
            completed_steps: Novo número de passos completados
            current_step: Novo passo atual
            current_action: Nova ação atual
        
        Returns:
            Progresso atualizado
        """
        updated = current_progress.copy()
        
        if completed_steps is not None:
            updated["completed_steps"] = completed_steps
            total = updated.get("total_steps", 1)
            updated["percentage"] = round((completed_steps / total * 100), 2)
        
        if current_step is not None:
            updated["current_step"] = current_step
        
        if current_action is not None:
            updated["current_action"] = current_action
        
        return updated
    
    @staticmethod
    def create_notification(
        message: str,
        notification_type: str = "info",
        dismissible: bool = True
    ) -> Dict[str, Any]:
        """
        Cria uma notificação para o usuário.
        
        Args:
            message: Mensagem da notificação
            notification_type: Tipo (info, warning, error, success)
            dismissible: Se pode ser dispensada
        
        Returns:
            Dicionário de notificação
        """
        return {
            "timestamp": datetime.now().isoformat(),
            "type": notification_type,
            "message": message,
            "dismissible": dismissible
        }


class CheckpointHelper:
    """Helper para criar e gerenciar checkpoints."""
    
    @staticmethod
    def create_checkpoint(
        completed_resources: Dict[str, Any],
        pending_steps: List[str],
        can_resume: bool = True
    ) -> Dict[str, Any]:
        """
        Cria um checkpoint de execução.
        
        Args:
            completed_resources: Recursos já criados (IDs de campanhas, adsets, etc)
            pending_steps: Passos que ainda faltam executar
            can_resume: Se pode retomar deste ponto
        
        Returns:
            Dicionário formatado para checkpoint_data
        """
        return {
            "checkpoint_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "completed_resources": completed_resources,
            "pending_steps": pending_steps,
            "can_resume": can_resume
        }
    
    @staticmethod
    def update_checkpoint(
        checkpoint: Dict[str, Any],
        new_resource: Optional[Dict[str, str]] = None,
        completed_step: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Atualiza um checkpoint existente.
        
        Args:
            checkpoint: Checkpoint atual
            new_resource: Novo recurso criado para adicionar
            completed_step: Passo completado para remover de pending
        
        Returns:
            Checkpoint atualizado
        """
        updated = checkpoint.copy()
        
        if new_resource:
            updated["completed_resources"].update(new_resource)
        
        if completed_step and completed_step in updated["pending_steps"]:
            updated["pending_steps"].remove(completed_step)
        
        updated["timestamp"] = datetime.now().isoformat()
        
        return updated
    
    @staticmethod
    def create_rollback_plan(
        resources_to_delete: List[Dict[str, str]],
        rollback_reason: str,
        actions_to_reverse: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Cria um plano de rollback.
        
        Args:
            resources_to_delete: Lista de recursos para deletar
            rollback_reason: Razão do rollback
            actions_to_reverse: Ações para reverter (opcional)
        
        Returns:
            Dicionário formatado para rollback_plan
        """
        return {
            "resources_to_delete": resources_to_delete,
            "actions_to_reverse": actions_to_reverse or [],
            "rollback_reason": rollback_reason
        }


class CacheHelper:
    """Helper para criar e gerenciar cache."""
    
    @staticmethod
    def create_cache(
        cache_key: str,
        data: Any,
        ttl: int = 3600,  # 1 hora por padrão
        is_valid: bool = True
    ) -> Dict[str, Any]:
        """
        Cria um cache de resultados.
        
        Args:
            cache_key: Chave única do cache
            data: Dados a serem cacheados
            ttl: Tempo de vida em segundos
            is_valid: Se o cache é válido
        
        Returns:
            Dicionário formatado para cached_results
        """
        return {
            "cache_key": cache_key,
            "timestamp": datetime.now().isoformat(),
            "ttl": ttl,
            "data": data,
            "is_valid": is_valid
        }
    
    @staticmethod
    def is_cache_valid(cache: Dict[str, Any]) -> bool:
        """
        Verifica se um cache ainda é válido.
        
        Args:
            cache: Cache a verificar
        
        Returns:
            True se o cache ainda é válido
        """
        if not cache.get("is_valid", False):
            return False
        
        timestamp = datetime.fromisoformat(cache["timestamp"])
        ttl = cache.get("ttl", 0)
        elapsed = (datetime.now() - timestamp).total_seconds()
        
        return elapsed < ttl


class WorkflowHelper:
    """Helper para criar e gerenciar workflows."""
    
    @staticmethod
    def create_workflow_context(
        workflow_type: str,
        workflow_stage: str,
        workflow_data: Dict[str, Any],
        workflow_history: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Cria um contexto de workflow.
        
        Args:
            workflow_type: Tipo (creation, modification, analysis, optimization)
            workflow_stage: Estágio atual
            workflow_data: Dados do workflow
            workflow_history: Histórico de ações
        
        Returns:
            Dicionário formatado para workflow_context
        """
        return {
            "workflow_type": workflow_type,
            "workflow_stage": workflow_stage,
            "workflow_data": workflow_data,
            "workflow_history": workflow_history or []
        }
    
    @staticmethod
    def create_draft(
        draft_data: Dict[str, Any],
        can_publish: bool = False
    ) -> Dict[str, Any]:
        """
        Cria um rascunho.
        
        Args:
            draft_data: Dados do rascunho
            can_publish: Se pode ser publicado
        
        Returns:
            Dicionário formatado para draft_mode
        """
        return {
            "is_draft": True,
            "draft_id": str(uuid.uuid4()),
            "draft_data": draft_data,
            "can_publish": can_publish,
            "last_saved": datetime.now().isoformat()
        }
