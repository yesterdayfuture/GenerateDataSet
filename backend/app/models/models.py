"""
数据库模型定义

此模块定义了系统中所有的SQLAlchemy ORM模型，包括：
- User: 用户模型
- File: 文件模型
- GenerationRole: 角色模板模型
- ModelConfig: 模型配置模型
- Task: 任务模型
- QAPair: 问答对模型
- OperationLog: 操作日志模型

每个模型都定义了相应的表结构、列属性和关系映射。
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class UserRole(str, enum.Enum):
    """
    用户角色枚举

    定义系统中的用户角色类型：
    - ADMIN: 管理员，拥有所有权限，可以管理所有用户和资源
    - USER: 普通用户，只能访问和管理自己创建的资源和任务
    """
    ADMIN = "admin"
    USER = "user"

class User(Base):
    """
    用户模型

    存储系统用户的基本信息，包括认证凭据、角色和创建时间等。
    每个用户可以拥有多个文件、问答对、任务和操作日志。
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, comment="用户ID，主键")
    username = Column(String(50), unique=True, index=True, nullable=False, comment="用户名，唯一索引")
    email = Column(String(100), unique=True, index=True, nullable=False, comment="用户邮箱，唯一索引")
    hashed_password = Column(String(255), nullable=False, comment="密码哈希值")
    role = Column(Enum(UserRole), default=UserRole.USER, comment="用户角色：admin或user")
    is_active = Column(Boolean, default=True, comment="账户是否激活")
    created_at = Column(DateTime, default=datetime.utcnow, comment="账户创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    files = relationship("File", back_populates="owner", cascade="all, delete-orphan")
    qa_pairs = relationship("QAPair", back_populates="creator", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="creator", cascade="all, delete-orphan")
    operation_logs = relationship("OperationLog", back_populates="user", cascade="all, delete-orphan")

class File(Base):
    """
    文件模型

    存储用户上传的文件信息，包括原始文件名、存储路径、文件大小等。
    文件上传后会提取文本内容并分割成段落存储。
    """
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True, comment="文件ID，主键")
    filename = Column(String(255), nullable=False, comment="存储的文件名")
    original_filename = Column(String(255), nullable=False, comment="原始文件名")
    file_path = Column(String(500), nullable=False, comment="文件存储路径")
    file_size = Column(Integer, comment="文件大小（字节）")
    file_type = Column(String(50), comment="文件类型：txt、pdf、docx")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="上传用户ID")
    is_deleted = Column(Boolean, default=False, comment="是否被删除（软删除）")
    created_at = Column(DateTime, default=datetime.utcnow, comment="上传时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    owner = relationship("User", back_populates="files")
    qa_pairs = relationship("QAPair", back_populates="source_file", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="file")

class GenerationRole(Base):
    """
    角色模板模型

    定义QA生成的Prompt模板，每个角色包含名称、描述和预设的Prompt内容。
    用户可以创建自定义角色，管理员可以创建预设角色。
    """
    __tablename__ = "generation_roles"

    id = Column(Integer, primary_key=True, index=True, comment="角色ID，主键")
    name = Column(String(100), unique=True, nullable=False, comment="角色名称，唯一")
    description = Column(Text, comment="角色描述")
    is_preset = Column(Boolean, default=False, comment="是否为预设角色（管理员创建）")
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="创建用户ID")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    qa_pairs = relationship("QAPair", back_populates="role")

class ModelConfig(Base):
    """
    模型配置模型

    存储LLM模型的配置信息，包括API密钥、API地址、模型名称等参数。
    支持OpenAI兼容的API配置。
    """
    __tablename__ = "model_configs"

    id = Column(Integer, primary_key=True, index=True, comment="配置ID，主键")
    name = Column(String(100), nullable=False, comment="配置名称")
    description = Column(Text, comment="配置描述")
    model_type = Column(String(50), default="openai", comment="模型类型，默认openai")
    api_key = Column(String(255), comment="API密钥")
    base_url = Column(String(255), default="https://api.openai.com/v1", comment="API基础URL")
    model_name = Column(String(100), default="gpt-4", comment="模型名称")
    temperature = Column(Float, default=0.7, comment="生成温度参数")
    max_tokens = Column(Integer, default=2000, comment="最大生成token数")
    is_active = Column(Boolean, default=True, comment="配置是否启用")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    tasks = relationship("Task", back_populates="model")

class PromptTemplate(Base):
    """
    提示词模板模型

    存储用于生成问答对的提示词模板。
    每个模板包含系统提示词和用户提示词格式。
    """
    __tablename__ = "prompt_templates"

    id = Column(Integer, primary_key=True, index=True, comment="模板ID，主键")
    name = Column(String(100), nullable=False, comment="模板名称")
    description = Column(Text, comment="模板描述")
    system_prompt = Column(Text, nullable=False, comment="系统提示词")
    user_prompt_template = Column(Text, nullable=False, comment="用户提示词模板")
    is_default = Column(Boolean, default=False, comment="是否为默认模板")
    is_active = Column(Boolean, default=True, comment="模板是否启用")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    tasks = relationship("Task", back_populates="prompt_template")

class TaskStatus(str, enum.Enum):
    """
    任务状态枚举

    定义QA生成任务的生命周期状态：
    - PENDING: 待处理，任务刚创建还未启动
    - RUNNING: 运行中，任务正在处理中
    - COMPLETED: 已完成，任务成功完成
    - PAUSED: 已暂停，任务被用户暂停
    - TERMINATED: 已终止，任务被强制终止
    - FAILED: 失败，任务执行过程中出错
    """
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PAUSED = "paused"
    TERMINATED = "terminated"
    FAILED = "failed"

class Task(Base):
    """
    任务模型

    表示一个QA对的生成任务，包含任务配置、进度跟踪和执行状态。
    任务会关联特定的文件、角色和模型配置。
    """
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, comment="任务ID，主键")
    name = Column(String(200), nullable=False, comment="任务名称")
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False, comment="源文件ID")
    role_ids = Column(Text, nullable=False, comment="角色ID列表（JSON格式）")
    model_id = Column(Integer, ForeignKey("model_configs.id"), nullable=False, comment="模型配置ID")
    prompt_template_id = Column(Integer, ForeignKey("prompt_templates.id"), nullable=True, comment="提示词模板ID")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="创建用户ID")
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, comment="任务当前状态")
    generate_chain_of_thought = Column(Boolean, default=False, comment="是否生成思考链")
    progress = Column(Float, default=0.0, comment="任务进度（0-100%）")
    total_segments = Column(Integer, default=0, comment="总段落数")
    processed_segments = Column(Integer, default=0, comment="已处理段落数")
    error_message = Column(Text, comment="错误信息（如果任务失败）")
    log_content = Column(Text, comment="任务执行日志")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")
    started_at = Column(DateTime, comment="任务开始时间")
    completed_at = Column(DateTime, comment="任务完成时间")

    file = relationship("File", back_populates="tasks")
    model = relationship("ModelConfig", back_populates="tasks")
    prompt_template = relationship("PromptTemplate", back_populates="tasks")
    creator = relationship("User", back_populates="tasks")

class QAPair(Base):
    """
    问答对模型

    存储从文件内容生成的问答对，包含问题、答案和可选的思考链。
    每个问答对关联特定的来源文件、段落和角色。
    """
    __tablename__ = "qa_pairs"

    id = Column(Integer, primary_key=True, index=True, comment="问答对ID，主键")
    question = Column(Text, nullable=False, comment="问题内容")
    answer = Column(Text, nullable=False, comment="答案内容")
    chain_of_thought = Column(Text, comment="思考链（CoT）")
    source_file_id = Column(Integer, ForeignKey("files.id"), nullable=False, comment="来源文件ID")
    source_paragraph = Column(Integer, comment="来源段落索引")
    source_text = Column(Text, comment="来源段落原文")
    role_id = Column(Integer, ForeignKey("generation_roles.id"), nullable=False, comment="生成时使用的角色ID")
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True, comment="生成任务ID")
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="创建用户ID")
    rating = Column(Integer, comment="质量评分（1-5）")
    is_deleted = Column(Boolean, default=False, comment="是否被删除（软删除）")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")

    source_file = relationship("File", back_populates="qa_pairs")
    role = relationship("GenerationRole", back_populates="qa_pairs")
    creator = relationship("User", back_populates="qa_pairs")

class OperationType(str, enum.Enum):
    """
    操作类型枚举

    定义系统支持的操作类型，用于日志记录：
    - CREATE: 创建资源
    - UPDATE: 更新资源
    - DELETE: 删除资源
    - LOGIN: 用户登录
    - LOGOUT: 用户登出
    - UPLOAD: 上传文件
    - DOWNLOAD: 下载文件
    - EXECUTE: 执行操作（如启动任务）
    """
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    EXECUTE = "execute"

class OperationLog(Base):
    """
    操作日志模型

    记录用户在系统中的所有操作，用于审计和追踪。
    包括操作类型、涉及的资源和操作详情。
    """
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, index=True, comment="日志ID，主键")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作用户ID")
    operation_type = Column(Enum(OperationType), nullable=False, comment="操作类型")
    resource_type = Column(String(50), comment="资源类型：如 user、file、task 等")
    resource_id = Column(Integer, comment="资源ID")
    description = Column(Text, comment="操作描述")
    ip_address = Column(String(50), comment="操作IP地址")
    user_agent = Column(String(255), comment="用户代理字符串")
    created_at = Column(DateTime, default=datetime.utcnow, comment="操作时间")

    user = relationship("User", back_populates="operation_logs")

class Paragraph(Base):
    """
    文件段落模型

    存储从上传文件中提取的段落内容。
    每个段落关联一个文件，用于逐段进行QA生成。
    """
    __tablename__ = "paragraphs"

    id = Column(Integer, primary_key=True, index=True, comment="段落ID，主键")
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False, comment="所属文件ID")
    paragraph_index = Column(Integer, nullable=False, comment="段落在文件中的索引顺序")
    content = Column(Text, nullable=False, comment="段落文本内容")
    char_count = Column(Integer, comment="段落字符数")
