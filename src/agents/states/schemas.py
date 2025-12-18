"""
Modelos Pydantic para a validação e estruturação dos dados do AgentState.
"""
from typing import Dict, Any, List, Optional, Literal
from pydantic import BaseModel, Field

class SessionInfo(BaseModel):
    user_id: str
    username: str
    conversation_id: str

class ModificationRequest(BaseModel):
    entity_type: Literal["campaign", "adset", "ad"]
    entity_id: str
    changes: Dict[str, Any]

class ValidationStatus(BaseModel):
    is_valid: bool
    checks_passed: List[str] = Field(default_factory=list)
    checks_failed: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    can_proceed: bool

class PrerequisitesCheck(BaseModel):
    account_active: bool
    budget_available: float
    permissions_ok: bool
    api_limits_ok: bool
    missing_requirements: List[str] = Field(default_factory=list)

class ExecutionProgress(BaseModel):
    current_step: str
    total_steps: int
    completed_steps: int
    percentage: float
    estimated_time_remaining: Optional[int] = None
    current_action: str

class UserNotification(BaseModel):
    timestamp: str
    type: Literal["info", "warning", "error", "success"]
    message: str
    dismissible: bool = True

class CheckpointData(BaseModel):
    checkpoint_id: str
    timestamp: str
    completed_resources: Dict[str, Any] = Field(default_factory=dict)
    pending_steps: List[str] = Field(default_factory=list)
    can_resume: bool

class RollbackPlan(BaseModel):
    resources_to_delete: List[Dict[str, str]] = Field(default_factory=list)
    actions_to_reverse: List[Dict[str, Any]] = Field(default_factory=list)
    rollback_reason: str

class CachedResult(BaseModel):
    cache_key: str
    timestamp: str
    ttl: int
    data: Any
    is_valid: bool

class WorkflowContext(BaseModel):
    workflow_type: Literal["creation", "modification", "analysis", "optimization"]
    workflow_stage: str
    workflow_data: Dict[str, Any] = Field(default_factory=dict)
    workflow_history: List[str] = Field(default_factory=list)

class DraftMode(BaseModel):
    is_draft: bool
    draft_id: str
    draft_data: Dict[str, Any] = Field(default_factory=dict)
    can_publish: bool
    last_saved: str

