"""
数据库连接和会话管理模块

提供SQLAlchemy数据库引擎和会话的创建与管理功能。
使用SQLite数据库，通过会话工厂模式提供数据库操作接口。
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# 根据配置创建数据库引擎
# echo=settings.DATABASE_ECHO: 控制是否输出SQL语句，用于调试
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite特定参数，允许跨线程访问
    echo=settings.DATABASE_ECHO
)

# 创建会话工厂
# autocommit=False: 默认不自动提交，需要在代码中显式提交事务
# autoflush=False: 禁用自动刷新，避免不必要的数据库查询
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基类，所有数据库模型都继承此类
# declarative_base()返回一个基类，模型类通过继承它来获得SQLAlchemy的功能
Base = declarative_base()

def get_db():
    """
    获取数据库会话的依赖函数

    这是一个FastAPI依赖函数，用于在API端点中获取数据库会话。
    每次请求都会创建一个新的会话，请求结束后自动关闭。

    用法:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()

    Yields:
        Session: 数据库会话对象
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    初始化数据库

    创建所有表结构。此函数通常在应用程序启动时调用一次。
    如果表已存在，SQLAlchemy会自动跳过创建（不会重复创建）。
    """
    Base.metadata.create_all(bind=engine)
