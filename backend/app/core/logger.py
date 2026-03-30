"""
日志记录模块

提供统一的操作日志记录功能，用于审计和追踪用户的操作行为。
支持记录操作类型、资源类型、资源ID和操作详情。
"""

from sqlalchemy.orm import Session
from app.models.models import OperationLog, OperationType
from datetime import datetime

def log_operation(
    db: Session,
    user_id: int,
    operation_type: str,
    resource_type: str = None,
    resource_id: int = None,
    details: str = None,
    ip_address: str = None,
    user_agent: str = None
) -> OperationLog:
    """
    记录操作日志

    在数据库中创建一条操作日志记录，用于审计和追踪用户操作。

    Args:
        db: 数据库会话
        user_id: 操作用户的ID
        operation_type: 操作类型，字符串形式（如 "create", "update", "delete"）
        resource_type: 资源类型（如 "user", "file", "task"）
        resource_id: 资源ID
        details: 操作详情描述
        ip_address: 客户端IP地址
        user_agent: 客户端User-Agent字符串

    Returns:
        OperationLog: 创建的日志记录对象
    """
    # 将字符串操作类型转换为枚举
    try:
        op_type = OperationType(operation_type)
    except ValueError:
        op_type = OperationType.EXECUTE

    # 创建日志记录
    log = OperationLog(
        user_id=user_id,
        operation_type=op_type,
        resource_type=resource_type,
        resource_id=resource_id,
        description=details,
        ip_address=ip_address,
        user_agent=user_agent,
        created_at=datetime.utcnow()
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    return log
