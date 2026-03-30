from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ModelConfigBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    model_type: str = "openai"

class ModelConfigCreate(ModelConfigBase):
    api_key: Optional[str] = None
    base_url: Optional[str] = Field(default="https://api.openai.com/v1")
    model_name: str = "gpt-4"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=2000, ge=1, le=4000)

class ModelConfigUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0, le=2)
    max_tokens: Optional[int] = Field(None, ge=1, le=4000)
    is_active: Optional[bool] = None

class ModelConfigResponse(ModelConfigBase):
    id: int
    base_url: Optional[str]
    model_name: str
    temperature: float
    max_tokens: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ModelConfigListResponse(BaseModel):
    total: int
    items: List[ModelConfigResponse]
