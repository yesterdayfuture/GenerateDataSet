from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, UserRole, OperationType
from app.schemas.user import UserResponse, UserCreate, UserUpdate
from app.api.deps import get_current_user, require_admin
from app.core.security import get_password_hash
from app.services.log_service import log_operation

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/", response_model=List[UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    username: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    获取用户列表

    返回所有用户列表，支持用户名搜索和日期范围筛选。

    Args:
        skip: 跳过的记录数
        limit: 返回的记录数上限
        username: 按用户名筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        db: 数据库会话
        current_user: 当前登录用户（必须是管理员）

    Returns:
        List[UserResponse]: 用户列表
    """
    query = db.query(User)

    if username:
        query = query.filter(User.username.like(f"%{username}%"))

    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(User.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(User.created_at <= end_dt)

    users = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
    return users

@router.get("/count", response_model=dict)
def count_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    获取用户总数

    返回用户总数，用于仪表盘统计。

    Args:
        db: 数据库会话
        current_user: 当前登录用户（必须是管理员）

    Returns:
        dict: 包含用户总数
    """
    total = db.query(User).count()
    return {"total": total}

@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if user_data.email:
        existing = db.query(User).filter(User.email == user_data.email, User.id != user_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use"
            )
        user.email = user_data.email

    if user_data.password:
        user.hashed_password = get_password_hash(user_data.password)

    if user_data.role is not None:
        user.role = UserRole.ADMIN if user_data.role == "admin" else UserRole.USER

    if user_data.is_active is not None:
        user.is_active = user_data.is_active

    db.commit()
    db.refresh(user)

    log_operation(db, current_user.id, OperationType.UPDATE, "user", user.id, f"Updated user {user.username}")

    return user

@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete yourself"
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if user.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete another admin"
        )

    db.delete(user)
    db.commit()

    log_operation(db, current_user.id, OperationType.DELETE, "user", user_id, f"Deleted user {user.username}")

    return {"message": "User deleted successfully"}

@router.post("/", response_model=UserResponse)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    existing = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )

    user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        role=UserRole.ADMIN if user_data.role == "admin" else UserRole.USER
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    log_operation(db, current_user.id, OperationType.CREATE, "user", user.id, f"Created user {user.username}")

    return user