from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class OperationType(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    EXECUTE = "execute"

class OperationLogResponse(BaseModel):
    id: int
    user_id: int
    operation_type: OperationType
    resource_type: Optional[str]
    resource_id: Optional[int]
    description: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class OperationLogListResponse(BaseModel):
    total: int
    items: List[OperationLogResponse]
