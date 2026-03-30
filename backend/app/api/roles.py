from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, GenerationRole, OperationType
from app.schemas.role import GenerationRoleCreate, GenerationRoleResponse, GenerationRoleUpdate, GenerationRoleListResponse
from app.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/roles", tags=["roles"])

DEFAULT_ROLES = [
    {"name": "普通用户", "description": "普通用户视角", "is_preset": True},
    {"name": "学生", "description": "学生视角，问题基础且具体", "is_preset": True},
    {"name": "数学老师", "description": "数学老师视角，问题深入且严谨", "is_preset": True},
    {"name": "程序员", "description": "程序员视角，关注技术实现和逻辑", "is_preset": True},
    {"name": "产品经理", "description": "产品经理视角，关注需求和用户体验", "is_preset": True},
]

def init_default_roles(db: Session):
    for role_data in DEFAULT_ROLES:
        existing = db.query(GenerationRole).filter(GenerationRole.name == role_data["name"]).first()
        if not existing:
            role = GenerationRole(**role_data)
            db.add(role)
    db.commit()

@router.get("/", response_model=GenerationRoleListResponse)
def list_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    include_inactive: bool = False,
    name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取角色列表

    返回角色列表，支持名称模糊搜索和日期范围筛选。

    Args:
        skip: 跳过的记录数
        limit: 返回的记录数上限
        include_inactive: 是否包含未激活的角色
        name: 按角色名称筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        GenerationRoleListResponse: 包含total和items
    """
    init_default_roles(db)

    query = db.query(GenerationRole)

    if name:
        query = query.filter(GenerationRole.name.like(f"%{name}%"))

    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(GenerationRole.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(GenerationRole.created_at <= end_dt)

    total = query.count()
    roles = query.order_by(GenerationRole.created_at.desc()).offset(skip).limit(limit).all()

    return {"total": total, "items": roles}

@router.post("/", response_model=GenerationRoleResponse)
def create_role(
    role_data: GenerationRoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    existing = db.query(GenerationRole).filter(GenerationRole.name == role_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role name already exists"
        )

    role = GenerationRole(
        name=role_data.name,
        description=role_data.description,
        is_preset=False,
        created_by_id=current_user.id
    )

    db.add(role)
    db.commit()
    db.refresh(role)

    return role

@router.get("/{role_id}", response_model=GenerationRoleResponse)
def get_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    role = db.query(GenerationRole).filter(GenerationRole.id == role_id).first()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )
    return role

@router.put("/{role_id}", response_model=GenerationRoleResponse)
def update_role(
    role_id: int,
    role_data: GenerationRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    role = db.query(GenerationRole).filter(GenerationRole.id == role_id).first()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )

    if role.is_preset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify preset roles"
        )

    if role_data.name:
        existing = db.query(GenerationRole).filter(
            GenerationRole.name == role_data.name,
            GenerationRole.id != role_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role name already exists"
            )
        role.name = role_data.name

    if role_data.description is not None:
        role.description = role_data.description

    db.commit()
    db.refresh(role)

    return role

@router.delete("/{role_id}")
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    role = db.query(GenerationRole).filter(GenerationRole.id == role_id).first()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )

    if role.is_preset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete preset roles"
        )

    db.delete(role)
    db.commit()

    return {"message": "Role deleted successfully"}

@router.post("/batch-delete")
def batch_delete_roles(
    role_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    批量删除角色

    Args:
        role_ids: 要删除的角色ID列表
        db: 数据库会话
        current_user: 当前登录用户（必须是管理员）

    Returns:
        dict: 包含删除成功的角色数量
    """
    roles = db.query(GenerationRole).filter(GenerationRole.id.in_(role_ids)).all()

    if not roles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No roles found"
        )

    preset_roles = [r for r in roles if r.is_preset]
    if preset_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete preset roles: {[r.name for r in preset_roles]}"
        )

    db.query(GenerationRole).filter(GenerationRole.id.in_(role_ids)).delete(synchronize_session=False)
    db.commit()

    return {"message": f"Successfully deleted {len(roles)} roles"}
