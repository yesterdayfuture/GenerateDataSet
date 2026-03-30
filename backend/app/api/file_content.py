from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.models import User, File
from app.schemas.file import FileContentResponse
from app.api.deps import get_current_user, check_file_access
from app.utils.file_utils import FileContentExtractor

router = APIRouter(prefix="/files", tags=["files"])

@router.get("/{file_id}/content", response_model=FileContentResponse)
def get_file_content(
    file_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_record = db.query(File).filter(File.id == file_id, File.is_deleted == False).first()

    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    if not check_file_access(file_record.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    try:
        result = FileContentExtractor.get_file_content(
            file_record.file_path,
            file_record.file_type,
            page=page,
            page_size=page_size
        )

        return FileContentResponse(
            id=file_record.id,
            filename=file_record.original_filename,
            content=result["content"],
            total_pages=result["total_pages"],
            current_page=result["current_page"],
            page_size=result["page_size"]
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reading file: {str(e)}"
        )
