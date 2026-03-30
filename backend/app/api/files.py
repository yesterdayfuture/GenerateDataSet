from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import uuid
import json
from app.core.database import get_db
from app.models.models import File as FileModel, User, Paragraph
from app.schemas.file import FileResponse, FileContentResponse
from app.api.deps import get_current_user, check_file_access
from app.core.logger import log_operation

router = APIRouter(prefix="/files", tags=["文件管理"])

# 文件存储目录
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")

def ensure_upload_dir():
    """确保上传目录存在，如果不存在则创建"""
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

def extract_text_from_file(file_path: str, file_type: str) -> str:
    """
    从不同类型的文件中提取文本内容

    支持的文件类型：
    - txt: 直接读取文本
    - pdf: 提取PDF文本（需要pdfplumber库）
    - docx: 提取Word文档文本（需要python-docx库）

    Args:
        file_path: 文件的完整路径
        file_type: 文件类型（txt、pdf、docx）

    Returns:
        str: 提取的文本内容
    """
    if file_type == "txt":
        # 文本文件直接读取
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    elif file_type == "pdf":
        # PDF文件提取文本
        try:
            import pdfplumber
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except ImportError:
            return "PDF提取需要安装 pdfplumber: pip install pdfplumber"

    elif file_type == "docx":
        # Word文档提取文本
        try:
            from docx import Document
            doc = Document(file_path)
            return "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            return "DOCX提取需要安装 python-docx: pip install python-docx"

    return ""

def split_into_paragraphs(text: str, max_chars: int = 500) -> List[str]:
    """
    将长文本分割成段落

    按换行符分割文本，然后将较长的段落进一步分割。
    每个段落的最大字符数由max_chars控制。

    Args:
        text: 输入的完整文本
        max_chars: 每个段落的最大字符数

    Returns:
        List[str]: 分割后的段落列表
    """
    # 先按换行符分割成基本段落
    raw_paragraphs = text.split('\n')

    paragraphs = []
    for para in raw_paragraphs:
        para = para.strip()
        if not para:
            continue

        # 如果段落太长，进一步分割
        if len(para) > max_chars:
            # 按句子分割（简单实现，以句号、问号、感叹号为界）
            sentences = []
            current = ""
            for char in para:
                current += char
                if char in '。！？.!?':
                    sentences.append(current.strip())
                    current = ""
            if current.strip():
                sentences.append(current.strip())

            # 将句子组合成段落，保持每段在max_chars以内
            current_para = ""
            for sentence in sentences:
                if len(current_para) + len(sentence) < max_chars:
                    current_para += sentence + " "
                else:
                    if current_para:
                        paragraphs.append(current_para.strip())
                    current_para = sentence + " "
            if current_para.strip():
                paragraphs.append(current_para.strip())
        else:
            paragraphs.append(para)

    return paragraphs

@router.get("/", response_model=dict)
async def get_files(
    skip: int = 0,
    limit: int = 100,
    filename: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取文件列表

    返回当前用户上传的文件列表，支持分页和筛选。
    管理员可以看到所有文件，普通用户只能看到自己的文件。

    Args:
        skip: 跳过的记录数，用于分页
        limit: 返回的记录数上限
        filename: 按文件名筛选（模糊匹配）
        start_date: 开始日期筛选（格式：YYYY-MM-DD）
        end_date: 结束日期筛选（格式：YYYY-MM-DD）
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        dict: 包含items（文件列表）和total（总记录数）
    """
    # 构建基础查询
    query = db.query(FileModel)

    # 普通用户只能看到自己的文件，管理员可以看到所有文件
    if current_user.role != "admin":
        query = query.filter(FileModel.user_id == current_user.id)

    # 文件名筛选（模糊匹配）
    if filename:
        query = query.filter(FileModel.original_filename.like(f"%{filename}%"))

    # 日期范围筛选
    if start_date:
        from datetime import datetime
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(FileModel.created_at >= start_dt)
    if end_date:
        from datetime import datetime
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        # 结束日期加一天，确保包含当天
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
        query = query.filter(FileModel.created_at <= end_dt)

    # 获取总记录数
    total = query.count()

    # 执行分页查询，按创建时间倒序排列
    files = query.order_by(FileModel.created_at.desc()).offset(skip).limit(limit).all()

    from app.schemas.file import FileResponse
    return {"items": [FileResponse.model_validate(f) for f in files], "total": total}

@router.post("/", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    上传新文件

    上传文件并存储到服务器，同时提取文本内容并分割成段落。
    支持的文件类型：txt、pdf、docx

    Args:
        file: 上传的文件对象
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        FileResponse: 创建的文件信息

    Raises:
        HTTPException: 当文件类型不支持或上传失败时返回错误
    """
    # 检查文件类型
    allowed_types = ["txt", "pdf", "docx"]
    file_ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''

    if file_ext not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，仅支持: {', '.join(allowed_types)}"
        )

    # 确保上传目录存在
    ensure_upload_dir()

    # 生成唯一文件名，避免文件名冲突
    unique_filename = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    try:
        # 保存文件到磁盘
        contents = await file.read()
        with open(file_path, 'wb') as f:
            f.write(contents)

        # 提取文件内容并分割成段落
        text_content = extract_text_from_file(file_path, file_ext)
        paragraphs = split_into_paragraphs(text_content)

        # 创建文件记录
        new_file = FileModel(
            filename=unique_filename,           # 存储的唯一文件名
            original_filename=file.filename,    # 原始文件名
            file_path=file_path,               # 文件存储路径
            file_type=file_ext,                # 文件类型
            file_size=len(contents),           # 文件大小（字节）
            user_id=current_user.id            # 上传用户ID
        )

        db.add(new_file)
        db.flush()  # 获取新文件的ID

        # 创建段落记录
        for idx, para_text in enumerate(paragraphs):
            paragraph = Paragraph(
                file_id=new_file.id,
                paragraph_index=idx,
                content=para_text,
                char_count=len(para_text)
            )
            db.add(paragraph)

        db.commit()
        db.refresh(new_file)

        # 记录操作日志
        log_operation(
            db=db,
            user_id=current_user.id,
            operation_type="upload",
            resource_type="file",
            resource_id=new_file.id,
            details=f"上传文件: {file.filename}, 大小: {len(contents)} bytes, 段落数: {len(paragraphs)}"
        )

        return new_file

    except Exception as e:
        # 如果发生错误，尝试删除已保存的文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件上传失败: {str(e)}"
        )

@router.get("/{file_id}", response_model=FileResponse)
async def get_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取指定文件的详情

    Args:
        file_id: 文件ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        FileResponse: 文件详情

    Raises:
        HTTPException: 当文件不存在或无权访问时返回404错误
    """
    # 查询文件
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )

    # 检查访问权限
    if not check_file_access(file.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问此文件"
        )

    return file

@router.put("/{file_id}", response_model=FileResponse)
async def update_file(
    file_id: int,
    filename: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新文件信息

    目前只支持更新文件名。

    Args:
        file_id: 文件ID
        filename: 新的文件名
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        FileResponse: 更新后的文件信息

    Raises:
        HTTPException: 当文件不存在或无权访问时返回错误
    """
    # 查询文件
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )

    # 检查访问权限
    if not check_file_access(file.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限修改此文件"
        )

    # 更新文件名
    file.original_filename = filename
    db.commit()
    db.refresh(file)

    # 记录操作日志
    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="update",
        resource_type="file",
        resource_id=file.id,
        details=f"更新文件名: {filename}"
    )

    return file

@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除文件

    删除文件记录及其关联的段落，同时删除磁盘上的文件。

    Args:
        file_id: 文件ID
        current_user: 当前登录用户
        db: 数据库会话

    Raises:
        HTTPException: 当文件不存在或无权访问时返回错误
    """
    # 查询文件
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )

    # 检查访问权限
    if not check_file_access(file.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限删除此文件"
        )

    # 删除磁盘上的文件
    if os.path.exists(file.file_path):
        os.remove(file.file_path)

    # 删除关联的段落记录
    db.query(Paragraph).filter(Paragraph.file_id == file_id).delete()

    # 删除文件记录
    file_name = file.original_filename
    db.delete(file)
    db.commit()

    # 记录操作日志
    log_operation(
        db=db,
        user_id=current_user.id,
        operation_type="delete",
        resource_type="file",
        resource_id=file_id,
        details=f"删除文件: {file_name}"
    )

@router.get("/{file_id}/content", response_model=FileContentResponse)
async def get_file_content(
    file_id: int,
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取文件内容（分页）

    返回文件的段落内容，支持分页获取。

    Args:
        file_id: 文件ID
        page: 页码，从1开始
        page_size: 每页段落数
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        FileContentResponse: 包含文件内容和段落统计

    Raises:
        HTTPException: 当文件不存在或无权访问时返回错误
    """
    # 查询文件
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )

    # 检查访问权限
    if not check_file_access(file.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="没有权限访问此文件"
        )

    # 计算分页参数
    skip = (page - 1) * page_size

    # 查询该页的段落
    paragraphs = db.query(Paragraph).filter(
        Paragraph.file_id == file_id
    ).order_by(Paragraph.paragraph_index).offset(skip).limit(page_size).all()

    # 计算总段落数
    total_paragraphs = db.query(Paragraph).filter(Paragraph.file_id == file_id).count()
    total_pages = (total_paragraphs + page_size - 1) // page_size

    # 合并段落内容
    content = "\n".join([p.content for p in paragraphs])

    return {
        "id": file_id,
        "filename": file.filename,
        "content": content,
        "total_pages": total_pages,
        "current_page": page,
        "page_size": page_size
    }
