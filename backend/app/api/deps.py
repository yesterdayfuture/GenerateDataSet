from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.models import User, UserRole
from typing import Optional

# OAuth2 密码 bearer 认证方案，用于从请求头中提取token
# tokenUrl: 登录接口的URL路径，FastAPI会自动处理401错误
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    获取当前登录用户

    这是一个依赖函数，用于在需要认证的API端点中获取当前用户信息。
    它会验证token的有效性，解析用户ID，然后从数据库中获取用户记录。

    Args:
        token: 从OAuth2PasswordBearer自动提取的JWT token
        db: 数据库会话，由Depends(get_db)自动注入

    Returns:
        User: 当前登录用户对象

    Raises:
        HTTPException: 当token无效、过期或用户不存在时抛出401错误
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 解码token并验证
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    # 从payload中提取用户ID（sub字段）
    user_id_str = payload.get("sub")
    if user_id_str is None:
        raise credentials_exception

    # 将用户ID从字符串转换为整数
    try:
        user_id = int(user_id_str)
    except (ValueError, TypeError):
        raise credentials_exception

    # 从数据库查询用户
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception

    # 检查用户是否被激活
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    获取当前活跃用户

    这是get_current_user的包装，确保返回的用户是活跃状态。
    用于需要验证用户状态的API端点。

    Args:
        current_user: 通过get_current_user依赖注入的用户对象

    Returns:
        User: 当前活跃用户对象

    Raises:
        HTTPException: 当用户被禁用时抛出400错误
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    要求当前用户是管理员

    这是一个权限检查依赖函数，用于保护只有管理员才能访问的API端点。
    如果当前用户不是管理员，则抛出403禁止访问错误。

    Args:
        current_user: 通过get_current_user依赖注入的用户对象

    Returns:
        User: 管理员用户对象

    Raises:
        HTTPException: 当用户不是管理员时抛出403错误
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

def check_file_access(file_user_id: int, current_user: User) -> bool:
    """
    检查用户对文件的访问权限

    用于验证当前用户是否有权限访问指定文件。
    管理员可以访问所有文件，普通用户只能访问自己上传的文件。

    Args:
        file_user_id: 文件所有者的用户ID
        current_user: 当前登录用户对象

    Returns:
        bool: 如果有权限访问返回True，否则返回False
    """
    # 管理员拥有所有文件的访问权限
    if current_user.role == UserRole.ADMIN:
        return True
    # 普通用户只能访问自己上传的文件
    return file_user_id == current_user.id
