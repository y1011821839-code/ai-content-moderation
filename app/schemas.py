from pydantic import BaseModel
from typing import Dict
from typing import Optional
from datetime import datetime

class ModerationResult(BaseModel):
    is_violation: bool
    confidence: float
    details: Dict[str, float]  #后续可以做多维度判断

class CheckRequest(BaseModel):
    text: str

class CheckResponse(BaseModel):
    text: str
    result: ModerationResult

class TaskCreateResponse(BaseModel):
    task_id: str

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str #后续改进为Enum
    result: Optional[ModerationResult] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None