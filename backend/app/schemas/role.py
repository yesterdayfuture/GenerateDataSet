from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class GenerationRoleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None

class GenerationRoleCreate(GenerationRoleBase):
    pass

class GenerationRoleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None

class GenerationRoleResponse(GenerationRoleBase):
    id: int
    is_preset: bool
    created_by_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True

class GenerationRoleListResponse(BaseModel):
    total: int
    items: List[GenerationRoleResponse]
