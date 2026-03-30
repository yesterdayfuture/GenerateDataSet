from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, OperationLog, OperationType
from app.schemas.log import OperationLogListResponse
from app.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/logs", tags=["logs"])

@router.get("/", response_model=OperationLogListResponse)
def list_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    operation_type: Optional[OperationType] = None,
    resource_type: Optional[str] = None,
    username: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取操作日志列表

    返回操作日志列表，支持用户名搜索和日期范围筛选。

    Args:
        skip: 跳过的记录数
        limit: 返回的记录数上限
        operation_type: 按操作类型筛选
        resource_type: 按资源类型筛选
        username: 按用户名筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        OperationLogListResponse: 包含total和items
    """
    query = db.query(OperationLog)

    if current_user.role.value != "admin":
        query = query.filter(OperationLog.user_id == current_user.id)

    if operation_type:
        query = query.filter(OperationLog.operation_type == operation_type)
    if resource_type:
        query = query.filter(OperationLog.resource_type == resource_type)

    # 按用户名筛选（需要关联User表）
    if username:
        query = query.join(User, OperationLog.user_id == User.id).filter(User.username.like(f"%{username}%"))

    # 日期范围筛选
    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(OperationLog.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(OperationLog.created_at <= end_dt)

    total = query.count()
    logs = query.order_by(OperationLog.created_at.desc()).offset(skip).limit(limit).all()

    return {"total": total, "items": logs}