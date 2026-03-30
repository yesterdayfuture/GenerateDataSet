from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, ModelConfig, OperationType
from app.schemas.model import ModelConfigCreate, ModelConfigResponse, ModelConfigUpdate, ModelConfigListResponse
from app.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/models", tags=["models"])

@router.get("/", response_model=ModelConfigListResponse)
def list_models(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取模型配置列表

    返回模型配置列表，支持名称模糊搜索和日期范围筛选。

    Args:
        skip: 跳过的记录数
        limit: 返回的记录数上限
        name: 按模型名称筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        ModelConfigListResponse: 包含total和items
    """
    query = db.query(ModelConfig)

    if name:
        query = query.filter(ModelConfig.name.like(f"%{name}%"))

    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(ModelConfig.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(ModelConfig.created_at <= end_dt)

    total = query.count()
    models = query.order_by(ModelConfig.created_at.desc()).offset(skip).limit(limit).all()

    return {"total": total, "items": models}

@router.post("/", response_model=ModelConfigResponse)
def create_model(
    model_data: ModelConfigCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    model = ModelConfig(
        name=model_data.name,
        description=model_data.description,
        model_type=model_data.model_type,
        api_key=model_data.api_key,
        base_url=model_data.base_url,
        model_name=model_data.model_name,
        temperature=model_data.temperature,
        max_tokens=model_data.max_tokens
    )

    db.add(model)
    db.commit()
    db.refresh(model)

    return model

@router.get("/{model_id}", response_model=ModelConfigResponse)
def get_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    model = db.query(ModelConfig).filter(ModelConfig.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    return model

@router.put("/{model_id}", response_model=ModelConfigResponse)
def update_model(
    model_id: int,
    model_data: ModelConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    model = db.query(ModelConfig).filter(ModelConfig.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )

    if model_data.name is not None:
        model.name = model_data.name
    if model_data.description is not None:
        model.description = model_data.description
    if model_data.api_key is not None:
        model.api_key = model_data.api_key
    if model_data.base_url is not None:
        model.base_url = model_data.base_url
    if model_data.model_name is not None:
        model.model_name = model_data.model_name
    if model_data.temperature is not None:
        model.temperature = model_data.temperature
    if model_data.max_tokens is not None:
        model.max_tokens = model_data.max_tokens
    if model_data.is_active is not None:
        model.is_active = model_data.is_active

    db.commit()
    db.refresh(model)

    return model

@router.delete("/{model_id}")
def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    model = db.query(ModelConfig).filter(ModelConfig.id == model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )

    db.delete(model)
    db.commit()

    return {"message": "Model deleted successfully"}

@router.post("/batch-delete")
def batch_delete_models(
    model_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    批量删除模型配置

    Args:
        model_ids: 要删除的模型ID列表
        db: 数据库会话
        current_user: 当前登录用户（必须是管理员）

    Returns:
        dict: 包含删除成功的模型数量
    """
    models = db.query(ModelConfig).filter(ModelConfig.id.in_(model_ids)).all()

    if not models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No models found"
        )

    db.query(ModelConfig).filter(ModelConfig.id.in_(model_ids)).delete(synchronize_session=False)
    db.commit()

    return {"message": f"Successfully deleted {len(models)} models"}