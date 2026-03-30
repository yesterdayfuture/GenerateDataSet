"""
应用配置模块

定义应用程序的所有配置参数，包括：
- 数据库配置
- JWT认证配置
- CORS配置
- 应用元数据
"""

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """
    应用配置类

    使用Pydantic的BaseSettings从环境变量加载配置。
    所有配置项都可以通过环境变量覆盖。
    """

    # 应用基本信息
    APP_NAME: str = "GenerateDataset"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "AI智能生成数据集平台"

    # API配置
    API_PREFIX: str = "/api/v1"

    # 别名兼容（用于兼容部分代码使用PROJECT_NAME和VERSION）
    @property
    def PROJECT_NAME(self) -> str:
        return self.APP_NAME

    @property
    def VERSION(self) -> str:
        return self.APP_VERSION

    # 数据库配置
    # 使用SQLite数据库，数据库文件位于项目根目录下的database.sqlite
    DATABASE_URL: str = "sqlite:///./database.sqlite"

    # JWT认证配置
    # SECRET_KEY: 用于签名JWT令牌的密钥，生产环境应使用复杂的随机字符串
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    # ALGORITHM: JWT签名算法
    ALGORITHM: str = "HS256"
    # ACCESS_TOKEN_EXPIRE_MINUTES: Token过期时间（分钟）
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS配置
    # 允许的前端域名列表
    BACKEND_CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]

    # 数据库调试模式
    # 设为True时会输出SQL语句，方便调试
    DATABASE_ECHO: bool = False

    class Config:
        """
        Pydantic配置

        env_file: 从.env文件加载环境变量
        case_sensitive: 配置名称大小写敏感
        """
        env_file = ".env"
        case_sensitive = True

# 创建全局配置实例
settings = Settings()
