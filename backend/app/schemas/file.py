from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class FileBase(BaseModel):
    filename: str
    original_filename: str

class FileCreate(FileBase):
    file_size: int
    file_type: str
    file_path: str

class FileResponse(FileBase):
    id: int
    file_size: int
    file_type: str
    user_id: int
    is_deleted: bool
    created_at: datetime

    class Config:
        from_attributes = True

class FileListResponse(BaseModel):
    total: int
    items: List[FileResponse]

class FileUpdate(BaseModel):
    filename: Optional[str] = None

class FileContentResponse(BaseModel):
    id: int
    filename: str
    content: str
    total_pages: int
    current_page: int
    page_size: int
