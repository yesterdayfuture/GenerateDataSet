from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum
import json

class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PAUSED = "paused"
    TERMINATED = "terminated"
    FAILED = "failed"

class TaskBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    generate_chain_of_thought: bool = False

class TaskCreate(TaskBase):
    file_id: int
    role_ids: List[int]
    model_id: int
    prompt_template_id: Optional[int] = None

class TaskUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    status: Optional[TaskStatus] = None

class TaskResponse(TaskBase):
    id: int
    file_id: int
    role_ids: List[int]
    model_id: int
    prompt_template_id: Optional[int]
    user_id: int
    status: TaskStatus
    progress: float
    total_segments: int
    processed_segments: int
    error_message: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True

    @validator('role_ids', pre=True)
    def parse_role_ids(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class TaskListResponse(BaseModel):
    total: int
    items: List[TaskResponse]

class TaskLogResponse(BaseModel):
    task_id: int
    log_content: str
