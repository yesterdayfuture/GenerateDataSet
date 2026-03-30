from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    """
    用户角色枚举

    定义系统中的用户角色类型：
    - ADMIN: 管理员，拥有所有权限
    - USER: 普通用户，只能访问自己的资源
    """
    ADMIN = "admin"
    USER = "user"

class UserBase(BaseModel):
    """
    用户基础Schema

    包含创建和更新用户时需要的基本字段验证
    """
    username: str = Field(..., min_length=3, max_length=50, description="用户名，最小3个字符")
    email: str = Field(..., description="用户邮箱地址")

    @validator('email')
    def validate_email(cls, v):
        """
        自定义邮箱验证器

        确保邮箱格式正确：
        - 必须包含@符号
        - 转换为小写存储
        """
        if not v or '@' not in v:
            raise ValueError('Invalid email format')
        return v.lower()

    @validator('username')
    def validate_username(cls, v):
        """
        自定义用户名验证器

        确保用户名：
        - 不包含空白字符
        """
        if any(white in v for white in [' ', '\t', '\n']):
            raise ValueError('Username should not contain whitespace')
        return v

class UserCreate(UserBase):
    """
    创建用户时的请求Schema

    继承自UserBase，添加password字段
    """
    password: str = Field(..., min_length=6, max_length=100, description="密码，最小6个字符")
    role: UserRole = Field(default=UserRole.USER, description="用户角色")

class UserUpdate(BaseModel):
    """
    更新用户时的请求Schema

    所有字段都是可选的，只更新提供的字段
    """
    email: Optional[str] = Field(None, description="用户邮箱地址")
    password: Optional[str] = Field(None, min_length=6, max_length=100, description="密码，最小6个字符")
    role: Optional[UserRole] = Field(None, description="用户角色")
    is_active: Optional[bool] = Field(None, description="是否激活")

    @validator('email')
    def validate_email(cls, v):
        """自定义邮箱验证器"""
        if v is not None and ('@' not in v):
            raise ValueError('Invalid email format')
        if v is not None:
            return v.lower()
        return v

class UserResponse(UserBase):
    """
    用户响应Schema

    返回用户信息时使用，不包含敏感字段如密码哈希
    """
    id: int = Field(..., description="用户ID")
    role: UserRole = Field(..., description="用户角色")
    is_active: bool = Field(..., description="是否激活")
    created_at: datetime = Field(..., description="创建时间")

    class Config:
        """Pydantic模型配置"""
        from_attributes = True

class Token(BaseModel):
    """
    JWT Token响应Schema

    登录成功后返回的token信息
    """
    access_token: str = Field(..., description="JWT访问令牌")
    token_type: str = Field(default="bearer", description="Token类型")

class TokenData(BaseModel):
    """
    Token中包含的数据Schema

    用于内部验证，不直接返回给客户端
    """
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None
