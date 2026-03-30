from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class QAPairBase(BaseModel):
    question: str
    answer: str

class QAPairCreate(QAPairBase):
    source_file_id: int
    source_paragraph: Optional[int] = None
    source_text: Optional[str] = None
    role_id: int
    task_id: Optional[int] = None
    chain_of_thought: Optional[str] = None

class QAPairUpdate(BaseModel):
    question: Optional[str] = None
    answer: Optional[str] = None
    chain_of_thought: Optional[str] = None
    rating: Optional[int] = Field(None, ge=1, le=5)

class QAPairResponse(QAPairBase):
    id: int
    chain_of_thought: Optional[str]
    source_file_id: int
    source_paragraph: Optional[int]
    source_text: Optional[str]
    role_id: int
    task_id: Optional[int]
    creator_id: int
    rating: Optional[int]
    is_deleted: bool
    created_at: datetime

    class Config:
        from_attributes = True

class QAPairListResponse(BaseModel):
    total: int
    items: List[QAPairResponse]

class QAPairExportRequest(BaseModel):
    qa_ids: Optional[List[int]] = None
    file_ids: Optional[List[int]] = None
    role_ids: Optional[List[int]] = None
    include_chain_of_thought: bool = False
    export_format: str = Field(default="json", pattern="^(csv|json|jsonl)$")

class ExportDataResponse(BaseModel):
    data: str
    filename: str
    content_type: str
