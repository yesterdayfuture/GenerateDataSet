"""
提示词模板管理API模块

提供提示词模板（Prompt Template）的增删改查功能。
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.models import User, PromptTemplate
from app.schemas.prompt import (
    PromptTemplateCreate,
    PromptTemplateUpdate,
    PromptTemplateResponse,
    PromptTemplateListResponse
)
from app.api.deps import get_current_user

router = APIRouter(prefix="/prompts", tags=["提示词管理"])


@router.get("/", response_model=PromptTemplateListResponse)
def list_prompts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),
    name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取提示词模板列表

    返回所有启用的提示词模板，支持名称搜索。
    """
    query = db.query(PromptTemplate).filter(PromptTemplate.is_active == True)

    if name:
        query = query.filter(PromptTemplate.name.contains(name))

    total = query.count()
    prompts = query.order_by(PromptTemplate.is_default.desc(), PromptTemplate.created_at.desc()).offset(skip).limit(limit).all()

    return {"total": total, "items": prompts}


@router.get("/{prompt_id}", response_model=PromptTemplateResponse)
def get_prompt(
    prompt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取提示词模板详情
    """
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="提示词模板不存在"
        )
    return prompt


@router.post("/", response_model=PromptTemplateResponse, status_code=status.HTTP_201_CREATED)
def create_prompt(
    prompt_data: PromptTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建提示词模板
    """
    if prompt_data.is_default:
        db.query(PromptTemplate).filter(PromptTemplate.is_default == True).update({"is_default": False})

    prompt = PromptTemplate(
        name=prompt_data.name,
        description=prompt_data.description,
        system_prompt=prompt_data.system_prompt,
        user_prompt_template=prompt_data.user_prompt_template,
        is_default=prompt_data.is_default,
        is_active=prompt_data.is_active
    )
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.put("/{prompt_id}", response_model=PromptTemplateResponse)
def update_prompt(
    prompt_id: int,
    prompt_data: PromptTemplateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新提示词模板
    """
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="提示词模板不存在"
        )

    if prompt_data.is_default and not prompt.is_default:
        db.query(PromptTemplate).filter(PromptTemplate.is_default == True).update({"is_default": False})

    update_data = prompt_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(prompt, key, value)

    db.commit()
    db.refresh(prompt)
    return prompt


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_prompt(
    prompt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除提示词模板（软删除）
    """
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="提示词模板不存在"
        )

    prompt.is_active = False
    db.commit()
