from sqlalchemy.orm import Session
from app.models.models import OperationLog, OperationType
from typing import Optional

def log_operation(
    db: Session,
    user_id: int,
    operation_type: OperationType,
    resource_type: str,
    resource_id: Optional[int] = None,
    description: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
):
    log_entry = OperationLog(
        user_id=user_id,
        operation_type=operation_type,
        resource_type=resource_type,
        resource_id=resource_id,
        description=description,
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.add(log_entry)
    db.commit()
    return log_entry
