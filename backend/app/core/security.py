from datetime import datetime, timedelta
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from app.core.config import settings

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否正确

    Args:
        plain_password: 明文密码
        hashed_password: 数据库中存储的哈希密码

    Returns:
        bool: 密码匹配返回True，否则返回False
    """
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    """
    对密码进行哈希加密

    Args:
        password: 明文密码

    Returns:
        str: 加密后的密码哈希值
    """
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    创建JWT访问令牌

    Args:
        data: 要编码到token中的数据字典，包含sub(用户ID)、username、role等信息
        expires_delta: token过期时间增量，如果不指定则使用配置文件中的默认时间

    Returns:
        str: 编码后的JWT token字符串
    """
    to_encode = data.copy()

    # 计算token过期时间
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    # 将过期时间添加到token数据中
    to_encode.update({"exp": expire})

    # 确保sub字段为字符串类型（JWT标准要求）
    to_encode["sub"] = str(to_encode["sub"])

    # 使用HS256算法对token进行编码
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    """
    解码并验证JWT访问令牌

    Args:
        token: JWT token字符串

    Returns:
        dict: 解码后的payload数据，如果验证失败返回None
    """
    try:
        # 使用SECRET_KEY和ALGORITHM验证并解码token
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError as e:
        print(f"JWT decode error: {e}")
        return None
