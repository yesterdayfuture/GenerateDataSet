"""
问答对管理API模块

提供问答对（QA Pair）的增删改查和导出功能，包括：
- 获取问答对列表（支持分页和多种筛选条件）
- 创建问答对
- 获取单个问答对详情
- 更新问答对（问题、答案、思考链、评分）
- 删除问答对（软删除）
- 批量导出问答对（支持CSV、JSON、JSONL格式）
- 批量更新评分
"""

import csv
import json
from io import StringIO
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, QAPair, File, GenerationRole, Task, TaskStatus, OperationType, ModelConfig
from app.schemas.qa_pair import QAPairCreate, QAPairResponse, QAPairUpdate, QAPairListResponse, QAPairExportRequest, ExportDataResponse
from app.api.deps import get_current_user, check_file_access

router = APIRouter(prefix="/qa-pairs", tags=["问答对管理"])

@router.get("/", response_model=QAPairListResponse)
def list_qa_pairs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),
    file_id: Optional[int] = None,
    role_id: Optional[int] = None,
    task_id: Optional[int] = None,
    task_name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_rating: Optional[int] = Query(None, ge=1, le=5),
    max_rating: Optional[int] = Query(None, ge=1, le=5),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取问答对列表

    返回当前用户的问答对列表，支持多种筛选条件和分页。
    管理员可以看到所有问答对，普通用户只能看到自己的。

    Args:
        skip: 跳过的记录数，用于分页（默认0）
        limit: 返回的记录数上限（默认50，最大1000）
        file_id: 按来源文件ID筛选
        role_id: 按角色ID筛选
        task_id: 按任务ID筛选
        task_name: 按任务名称筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        min_rating: 最低评分筛选（1-5）
        max_rating: 最高评分筛选（1-5）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        QAPairListResponse: 包含total（总数）和items（问答对列表）
    """
    # 基础查询：只查询未删除的问答对
    query = db.query(QAPair).filter(QAPair.is_deleted == False)

    # 权限过滤：普通用户只能看到自己的问答对
    if current_user.role.value != "admin":
        query = query.filter(QAPair.creator_id == current_user.id)

    # 根据筛选条件添加查询过滤
    if file_id:
        query = query.filter(QAPair.source_file_id == file_id)
    if role_id:
        query = query.filter(QAPair.role_id == role_id)
    if task_id:
        query = query.filter(QAPair.task_id == task_id)

    # 按任务名称筛选（需要关联Task表）
    if task_name:
        query = query.join(Task, QAPair.task_id == Task.id).filter(Task.name.like(f"%{task_name}%"))

    # 日期范围筛选
    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(QAPair.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(QAPair.created_at <= end_dt)

    if min_rating:
        query = query.filter(QAPair.rating >= min_rating)
    if max_rating:
        query = query.filter(QAPair.rating <= max_rating)

    # 获取符合条件的总记录数
    total = query.count()

    # 执行分页查询，按创建时间倒序排列
    qa_pairs = query.order_by(QAPair.created_at.desc()).offset(skip).limit(limit).all()

    return {"total": total, "items": qa_pairs}

@router.post("/", response_model=QAPairResponse)
def create_qa_pair(
    qa_data: QAPairCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建新的问答对

    手动创建一个问答对，需要提供问题、答案和来源文件等信息。
    通常用于用户手动补充或修正问答对。

    Args:
        qa_data: 问答对创建数据
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        QAPairResponse: 创建的问答对信息

    Raises:
        HTTPException: 当文件不存在、角色不存在或无权访问时返回错误
    """
    # 验证来源文件存在且未被删除
    file_record = db.query(File).filter(
        File.id == qa_data.source_file_id,
        File.is_deleted == False
    ).first()
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="来源文件不存在"
        )

    # 检查用户对文件的访问权限
    if not check_file_access(file_record.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问此文件"
        )

    # 验证角色存在
    role = db.query(GenerationRole).filter(GenerationRole.id == qa_data.role_id).first()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="角色不存在"
        )

    # 如果提供了任务ID，验证任务存在
    if qa_data.task_id:
        task = db.query(Task).filter(Task.id == qa_data.task_id).first()
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="关联的任务不存在"
            )

    # 创建问答对记录
    qa_pair = QAPair(
        question=qa_data.question,                          # 问题内容
        answer=qa_data.answer,                              # 答案内容
        chain_of_thought=qa_data.chain_of_thought,          # 思考链（可选）
        source_file_id=qa_data.source_file_id,              # 来源文件ID
        source_paragraph=qa_data.source_paragraph,          # 来源段落索引
        source_text=qa_data.source_text,                    # 来源段落原文（截取）
        role_id=qa_data.role_id,                            # 使用的角色ID
        task_id=qa_data.task_id,                            # 关联的任务ID（可选）
        creator_id=current_user.id                           # 创建用户ID
    )

    db.add(qa_pair)
    db.commit()
    db.refresh(qa_pair)

    return qa_pair

@router.get("/{qa_id}", response_model=QAPairResponse)
def get_qa_pair(
    qa_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取指定问答对的详情

    Args:
        qa_id: 问答对ID
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        QAPairResponse: 问答对详情

    Raises:
        HTTPException: 当问答对不存在或无权访问时返回错误
    """
    # 查询问答对（未删除）
    qa_pair = db.query(QAPair).filter(
        QAPair.id == qa_id,
        QAPair.is_deleted == False
    ).first()

    if not qa_pair:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问答对不存在"
        )

    # 权限检查：普通用户只能查看自己的问答对
    if current_user.role.value != "admin" and qa_pair.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问此问答对"
        )

    return qa_pair

@router.put("/{qa_id}", response_model=QAPairResponse)
def update_qa_pair(
    qa_id: int,
    qa_data: QAPairUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新问答对

    可以更新问答对的问题、答案、思考链和评分。
    所有字段都是可选的，只更新提供的字段。

    Args:
        qa_id: 问答对ID
        qa_data: 更新数据（所有字段可选）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        QAPairResponse: 更新后的问答对

    Raises:
        HTTPException: 当问答对不存在或无权访问时返回错误
    """
    # 查询问答对
    qa_pair = db.query(QAPair).filter(
        QAPair.id == qa_id,
        QAPair.is_deleted == False
    ).first()

    if not qa_pair:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问答对不存在"
        )

    # 权限检查
    if current_user.role.value != "admin" and qa_pair.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限修改此问答对"
        )

    # 只更新提供的字段（可选字段为None时不更新）
    if qa_data.question is not None:
        qa_pair.question = qa_data.question
    if qa_data.answer is not None:
        qa_pair.answer = qa_data.answer
    if qa_data.chain_of_thought is not None:
        qa_pair.chain_of_thought = qa_data.chain_of_thought
    if qa_data.rating is not None:
        qa_pair.rating = qa_data.rating

    db.commit()
    db.refresh(qa_pair)

    return qa_pair

@router.delete("/{qa_id}")
def delete_qa_pair(
    qa_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除问答对

    执行软删除，将is_deleted标志设为True。
    管理员可以删除任何问答对，普通用户只能删除自己的。

    Args:
        qa_id: 问答对ID
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        dict: 包含成功消息

    Raises:
        HTTPException: 当问答对不存在或无权访问时返回错误
    """
    # 查询问答对
    qa_pair = db.query(QAPair).filter(
        QAPair.id == qa_id,
        QAPair.is_deleted == False
    ).first()

    if not qa_pair:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问答对不存在"
        )

    # 权限检查
    if current_user.role.value != "admin" and qa_pair.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限删除此问答对"
        )

    # 软删除：设置删除标志
    qa_pair.is_deleted = True
    db.commit()

    return {"message": "问答对删除成功"}

@router.post("/batch-delete")
def batch_delete_qa_pairs(
    qa_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    批量删除问答对

    对指定的问答对执行软删除。管理员可以删除任何问答对，普通用户只能删除自己的。

    Args:
        qa_ids: 问答对ID列表
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        dict: 包含成功消息和删除数量
    """
    query = db.query(QAPair).filter(
        QAPair.id.in_(qa_ids),
        QAPair.is_deleted == False
    )

    if current_user.role.value != "admin":
        query = query.filter(QAPair.creator_id == current_user.id)

    qa_pairs = query.all()
    count = len(qa_pairs)

    for qa_pair in qa_pairs:
        qa_pair.is_deleted = True

    db.commit()

    return {"message": f"成功删除 {count} 个问答对", "count": count}

class BatchScoreRequest(BaseModel):
    qa_ids: List[int]
    model_id: int

@router.post("/batch-score")
def batch_score_qa_pairs(
    request: BatchScoreRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    批量评分问答对（异步执行）

    使用指定的模型对选定的问答对进行评分。评分过程在后台异步执行，
    不会阻塞API请求。

    Args:
        qa_ids: 问答对ID列表
        model_id: 用于评分的模型ID
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        dict: 包含成功消息和提交状态
    """
    import threading
    from app.core.config import settings

    model = db.query(ModelConfig).filter(ModelConfig.id == request.model_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模型不存在"
        )

    query = db.query(QAPair).filter(
        QAPair.id.in_(request.qa_ids),
        QAPair.is_deleted == False
    )

    if current_user.role.value != "admin":
        query = query.filter(QAPair.creator_id == current_user.id)

    qa_pairs = query.all()

    if not qa_pairs:
        return {"message": "没有找到需要评分的问答对", "count": 0}

    def score_task():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        engine = create_engine(settings.DATABASE_URL)
        SessionLocal = sessionmaker(bind=engine)
        db_scored = SessionLocal()

        try:
            from openai import OpenAI
            client = OpenAI(api_key=model.api_key, base_url=model.base_url if model.base_url else None)

            qa_pairs_scored = db_scored.query(QAPair).filter(QAPair.id.in_(request.qa_ids)).all()

            for qa_pair in qa_pairs_scored:
                try:
                    response = client.chat.completions.create(
                        model=model.model_name,
                        messages=[
                            {"role": "system", "content": "你是一个专业的问答质量评估员。请根据问答对的质量给出1-5分的评分，只返回一个数字。评分标准：1分=质量很差，2分=质量较差，3分=质量一般，4分=质量良好，5分=质量优秀。"},
                            {"role": "user", "content": f"问题：{qa_pair.question}\n答案：{qa_pair.answer}"}
                        ],
                        max_tokens=2000,
                        temperature=0
                    )
                    print(response)
                    rating_str = response.choices[0].message.content.strip()
                    print(f"原始评分结果: {rating_str}")
                    digits = ''.join(filter(str.isdigit, rating_str))
                    if digits:
                        rating = int(digits[0])
                        rating = max(1, min(5, rating))
                        qa_pair.rating = rating
                    else:
                        print(f"问答对 {qa_pair.id} 评分结果无法解析")
                except Exception as e:
                    print(f"问答对 {qa_pair.id} 评分失败: {str(e)}")

            db_scored.commit()
        except Exception as e:
            print(f"批量评分任务执行失败: {str(e)}")
            db_scored.rollback()
        finally:
            db_scored.close()

    thread = threading.Thread(target=score_task)
    thread.daemon = True
    thread.start()

    return {
        "message": f"评分任务已提交，将在后台执行",
        "count": len(qa_pairs)
    }

@router.post("/export", response_model=ExportDataResponse)
def export_qa_pairs(
    export_request: QAPairExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出问答对

    根据筛选条件导出问答对数据，支持三种格式：
    - CSV: 逗号分隔值格式
    - JSON: 标准的JSON数组格式
    - JSONL: 每行一个JSON对象的格式

    Args:
        export_request: 导出请求，包含筛选条件和导出格式
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        ExportDataResponse: 包含导出数据、文件名和内容类型

    Raises:
        HTTPException: 当没有找到符合条件的问答对时返回错误
    """
    # 基础查询
    query = db.query(QAPair).filter(QAPair.is_deleted == False)

    # 权限过滤
    if current_user.role.value != "admin":
        query = query.filter(QAPair.creator_id == current_user.id)

    # 根据请求的筛选条件过滤
    if export_request.qa_ids:
        # 指定了特定的问答对ID列表
        query = query.filter(QAPair.id.in_(export_request.qa_ids))
    if export_request.file_ids:
        # 按来源文件筛选
        query = query.filter(QAPair.source_file_id.in_(export_request.file_ids))
    if export_request.role_ids:
        # 按角色筛选
        query = query.filter(QAPair.role_id.in_(export_request.role_ids))

    # 获取所有符合条件的问答对
    qa_pairs = query.all()

    # 确定导出的字段
    fields = ["question", "answer"]  # 基本字段：问题和答案
    if export_request.include_chain_of_thought:
        # 如果包含思考链，添加到导出字段
        fields.append("chain_of_thought")
    fields.extend(["source_file_id", "source_paragraph", "role_id", "rating"])  # 扩展字段

    # 根据格式生成导出数据
    if export_request.export_format == "csv":
        # CSV格式导出
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()  # 写入表头
        for qa in qa_pairs:
            # 将每个问答对的指定字段写入CSV行
            row = {field: getattr(qa, field) for field in fields}
            writer.writerow(row)
        data = output.getvalue()
        filename = f"qa_pairs_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        content_type = "text/csv"

    elif export_request.export_format == "json":
        # JSON格式导出
        data_list = []
        for qa in qa_pairs:
            item = {field: getattr(qa, field) for field in fields}
            data_list.append(item)
        data = json.dumps(data_list, ensure_ascii=False, indent=2)
        filename = f"qa_pairs_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        content_type = "application/json"

    else:
        # JSONL格式导出（每行一个JSON对象）
        data_list = []
        for qa in qa_pairs:
            item = {field: getattr(qa, field) for field in fields}
            data_list.append(item)
        # 每个item单独一行，用换行符分隔
        data = "\n".join(json.dumps(item, ensure_ascii=False) for item in data_list)
        filename = f"qa_pairs_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        content_type = "application/jsonl"

    return {
        "data": data,
        "filename": filename,
        "content_type": content_type
    }

@router.post("/batch-rate")
def batch_rate_qa_pairs(
    qa_ids: List[int],
    rating: int = Query(..., ge=1, le=5),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    批量更新问答对评分

    为一组问答对设置相同的评分。
    管理员可以更新任何问答对，普通用户只能更新自己的。

    Args:
        qa_ids: 要更新评分的问答对ID列表
        rating: 新的评分值（1-5）
        db: 数据库会话
        current_user: 当前登录用户

    Returns:
        dict: 包含成功消息和更新的数量

    Raises:
        HTTPException: 当没有找到任何指定的问答对时返回错误
    """
    # 构建查询
    query = db.query(QAPair).filter(
        QAPair.id.in_(qa_ids),
        QAPair.is_deleted == False
    )

    # 权限过滤：普通用户只能更新自己的问答对
    if current_user.role.value != "admin":
        query = query.filter(QAPair.creator_id == current_user.id)

    # 获取所有匹配的问答对
    qa_pairs = query.all()

    if not qa_pairs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到指定的问答对"
        )

    # 批量更新评分
    for qa in qa_pairs:
        qa.rating = rating

    db.commit()

    return {
        "message": f"已更新 {len(qa_pairs)} 个问答对的评分",
        "count": len(qa_pairs)
    }
