from pydantic import BaseModel
from typing import Dict
from typing import Optional
from datetime import datetime

class ModerationResult(BaseModel):
    is_violation: bool
    confidence: float
    details: Dict[str, float]

class CheckRequest(BaseModel):
    text: str

class CheckResponse(BaseModel):
    text: str
    result: ModerationResult

class TaskCreateResponse(BaseModel):
    task_id: str

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[ModerationResult] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None