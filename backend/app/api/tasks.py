from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json
from app.core.database import get_db
from app.models.models import Task, User, TaskStatus
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.api.deps import get_current_user
from app.core.logger import log_operation
from app.core.task_processor import (
    start_task_in_background,
    pause_background_task,
    resume_background_task,
    stop_background_task
)
from app.core.config import settings

router = APIRouter(prefix="/tasks", tags=["任务管理"])

@router.get("/", response_model=dict)
async def get_tasks(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取任务列表

    返回当前用户的任务列表，支持分页和多种筛选。
    管理员可以看到所有任务，普通用户只能看到自己的任务。

    Args:
        skip: 跳过的记录数，用于分页
        limit: 返回的记录数上限
        status_filter: 按状态筛选任务（如 "pending", "running", "completed"）
        name: 按任务名称筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含items（任务列表）和total（总记录数）
    """
    query = db.query(Task)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    if status_filter:
        query = query.filter(Task.status == status_filter)

    if name:
        query = query.filter(Task.name.like(f"%{name}%"))

    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(Task.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(Task.created_at <= end_dt)

    total = query.count()

    tasks = query.order_by(Task.created_at.desc()).offset(skip).limit(limit).all()

    from app.schemas.task import TaskResponse
    return {"items": [TaskResponse.model_validate(t) for t in tasks], "total": total}

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建新任务

    创建一个新的QA对生成任务。

    Args:
        task_data: 任务创建数据，包含名称、文件ID、角色IDs、模型ID等
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        TaskResponse: 创建的任务信息

    Raises:
        HTTPException: 当文件或模型不存在时返回400错误
    """
    from app.models.models import File
    file = db.query(File).filter(
        File.id == task_data.file_id,
        File.user_id == current_user.id
    ).first()
    if not file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件不存在或无权访问"
        )

    from app.models.models import ModelConfig
    model = db.query(ModelConfig).filter(ModelConfig.id == task_data.model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="模型不存在"
        )

    new_task = Task(
        name=task_data.name,
        file_id=task_data.file_id,
        role_ids=json.dumps(task_data.role_ids),
        model_id=task_data.model_id,
        prompt_template_id=task_data.prompt_template_id,
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        generate_chain_of_thought=task_data.generate_chain_of_thought
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="create",
        resource_type="task",
        resource_id=new_task.id,
        details=f"创建任务: {new_task.name}"
    )

    return new_task

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取指定任务的详情

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        TaskResponse: 任务详情

    Raises:
        HTTPException: 当任务不存在或无权访问时返回404错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    return task

@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新任务信息

    目前只允许更新任务名称，且任务必须处于非运行状态。

    Args:
        task_id: 任务ID
        task_data: 任务更新数据
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        TaskResponse: 更新后的任务信息

    Raises:
        HTTPException: 当任务不存在、无权访问或任务正在运行时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status == TaskStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="运行中的任务无法编辑"
        )

    if task_data.name is not None:
        task.name = task_data.name

    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="update",
        resource_type="task",
        resource_id=task.id,
        details=f"更新任务: {task.name}"
    )

    return task

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除任务

    只有终止、完成、失败状态的任务才能被删除。
    运行中或暂停的任务需要先终止才能删除。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Raises:
        HTTPException: 当任务不存在、无权访问或任务无法删除时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status not in [TaskStatus.TERMINATED, TaskStatus.COMPLETED, TaskStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法删除状态为 {task.status} 的任务，只有终止、完成或失败状态的任务才能删除"
        )

    task_name = task.name
    db.delete(task)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="delete",
        resource_type="task",
        resource_id=task_id,
        details=f"删除任务: {task_name}"
    )

@router.post("/{task_id}/start", status_code=status.HTTP_200_OK)
async def start_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    启动任务

    启动一个处于待处理或终止状态的任务。
    任务会进入运行状态，并在后台开始处理文件段落生成QA对。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含成功消息

    Raises:
        HTTPException: 当任务不存在或无法启动时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status not in [TaskStatus.PENDING, TaskStatus.TERMINATED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法启动状态为 {task.status} 的任务，只能启动待处理或已终止的任务"
        )

    task.status = TaskStatus.RUNNING
    task.started_at = datetime.utcnow()
    task.updated_at = datetime.utcnow()
    db.commit()

    start_task_in_background(task_id, str(settings.DATABASE_URL))

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="start",
        resource_type="task",
        resource_id=task.id,
        details=f"启动任务: {task.name}"
    )

    return {"message": "任务已启动"}

@router.post("/{task_id}/pause", status_code=status.HTTP_200_OK)
async def pause_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    暂停任务

    暂停一个正在运行的任务。任务会在当前段落处理完成后暂停。
    可以通过恢复接口继续执行。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含成功消息

    Raises:
        HTTPException: 当任务不存在或无法暂停时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status != TaskStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法暂停状态为 {task.status} 的任务，只能暂停运行中的任务"
        )

    task.status = TaskStatus.PAUSED
    task.updated_at = datetime.utcnow()
    db.commit()

    pause_background_task(task_id)

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="pause",
        resource_type="task",
        resource_id=task.id,
        details=f"暂停任务: {task.name}"
    )

    return {"message": "任务已暂停"}

@router.post("/{task_id}/resume", status_code=status.HTTP_200_OK)
async def resume_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    恢复任务

    恢复一个已暂停的任务，继续处理剩余的段落。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含成功消息

    Raises:
        HTTPException: 当任务不存在或无法恢复时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status != TaskStatus.PAUSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法恢复状态为 {task.status} 的任务，只能恢复已暂停的任务"
        )

    task.status = TaskStatus.RUNNING
    task.updated_at = datetime.utcnow()
    db.commit()

    resume_background_task(task_id)

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="resume",
        resource_type="task",
        resource_id=task.id,
        details=f"恢复任务: {task.name}"
    )

    return {"message": "任务已恢复"}

@router.get("/{task_id}/log")
async def get_task_log(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取任务日志

    返回指定任务的执行日志。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含日志内容
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此任务"
        )

    return {
        "log": task.log_content or "",
        "status": task.status.value,
        "progress": task.progress,
        "processed_segments": task.processed_segments,
        "total_segments": task.total_segments
    }

@router.post("/{task_id}/terminate", status_code=status.HTTP_200_OK)
async def terminate_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    终止任务

    强制终止一个正在运行或已暂停的任务。
    任务会立即停止，不会继续处理剩余的段落。

    Args:
        task_id: 任务ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含成功消息

    Raises:
        HTTPException: 当任务不存在或无法终止时返回错误
    """
    query = db.query(Task).filter(Task.id == task_id)

    if current_user.role != "admin":
        query = query.filter(Task.user_id == current_user.id)

    task = query.first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    if task.status not in [TaskStatus.RUNNING, TaskStatus.PAUSED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无法终止状态为 {task.status} 的任务"
        )

    task.status = TaskStatus.TERMINATED
    task.completed_at = datetime.utcnow()
    task.updated_at = datetime.utcnow()
    db.commit()

    stop_background_task(task_id)

    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="terminate",
        resource_type="task",
        resource_id=task.id,
        details=f"终止任务: {task.name}"
    )

    return {"message": "任务已终止"}
