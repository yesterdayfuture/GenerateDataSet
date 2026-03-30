from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class PromptTemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    system_prompt: str
    user_prompt_template: str
    is_default: bool = False
    is_active: bool = True

class PromptTemplateCreate(PromptTemplateBase):
    pass

class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    user_prompt_template: Optional[str] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None

class PromptTemplateResponse(PromptTemplateBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PromptTemplateListResponse(BaseModel):
    total: int
    items: List[PromptTemplateResponse]