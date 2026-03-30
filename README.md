# GenerateDataset 智能生成数据集平台

基于AI技术的数据集生成平台，通过上传文件内容，利用大模型自动生成高质量的问答对数据集。

## 项目概述

GenerateDataset 是一个端到端的问答对数据集生成平台，旨在帮助用户快速构建高质量的训练数据集。用户只需上传包含文本内容的文件（txt、pdf、docx），系统会自动利用大语言模型（GPT）分析文本内容，并根据预设的角色生成对应的问答对。

### 核心价值

- **降本增效**：自动化生成问答对，无需人工标注，大幅提升数据集构建效率
- **质量保证**：支持思维链（Chain of Thought）模式，生成更具逻辑性的问答对
- **灵活可控**：支持自定义提示词模板，满足不同场景的生成需求
- **数据管理**：完善的数据管理功能，支持编辑、筛选、导出等操作

## 功能特性

### 用户与权限管理
- 支持管理员和普通用户两种角色
- 用户数据完全隔离，确保隐私安全
- 管理员可管理所有用户账户

### 文件管理
- 支持 txt、pdf、docx 三种文件格式上传
- 分页预览文件内容，方便查看
- 文件下载功能

### 角色管理
- 预设角色：普通用户、学生、数学老师、程序员、产品经理
- 支持创建自定义角色
- 支持角色名称搜索和批量删除

### 模型配置
- 支持多种模型参数配置（温度、最大token等）
- 支持名称搜索和批量删除
- 灵活切换不同模型

### 提示词管理
- 可自定义问答对生成的提示词模板
- 支持变量占位符：`{role_name}`、`{role_description}`、`{paragraph}`、`{include_cot}`
- 可设置默认模板

### 任务管理
- 创建任务时选择文件、角色、模型和提示词模板
- 支持任务的启动、暂停、终止操作
- 实时查看任务执行日志
- 任务进度追踪

### 问答对生成
- 基于OpenAI GPT模型自动生成问答对
- 支持思维链（Chain of Thought）模式
- 支持批量删除、导出、评分操作
- 任务名称过滤可下拉选择或手动输入

### 数据导出
- 支持 CSV、JSON、JSONL 三种导出格式
- 可选择性包含思维链等字段

### 操作日志
- 完整记录用户操作行为
- 管理员可查看所有用户的操作日志
- 支持按用户名和日期范围筛选

### 个人信息
- 支持查看和修改个人用户信息
- 非管理员用户仪表盘不显示用户总数

## 技术栈

- **后端**：FastAPI + SQLAlchemy + SQLite
- **前端**：Vue.js 3 + Element Plus + Pinia + Axios
- **AI**：OpenAI GPT-4 API

## 项目运行流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           GenerateDataset 工作流程                           │
└─────────────────────────────────────────────────────────────────────────────┘

     ┌──────────┐      ┌──────────┐      ┌──────────┐      ┌──────────┐
     │  登录    │ ──▶  │  上传    │ ──▶  │  创建    │ ──▶  │  启动    │
     │  系统    │      │  文件    │      │  任务    │      │  任务    │
     └──────────┘      └──────────┘      └──────────┘      └──────────┘
                                                                    │
                                                                    ▼
     ┌──────────┐      ┌──────────┐      ┌──────────┐      ┌──────────┐
     │  导出    │ ◀──  │  管理    │ ◀──  │  生成    │ ◀──  │  模型    │
     │  数据    │      │  问答    │      │  问答对  │      │  调用    │
     └──────────┘      └──────────┘      └──────────┘      └──────────┘


详细流程说明：
──────────────────────────────────────────────────────────────────────────────

1️⃣  用户登录
    │
    ▼
2️⃣  上传文件（支持 txt、pdf、docx）
    │
    ▼
3️⃣  配置生成参数
    ├─ 选择角色（预设或自定义）
    ├─ 选择模型（配置API参数）
    ├─ 选择提示词模板（可选）
    └─ 开启思维链（可选）
    │
    ▼
4️⃣  创建并启动任务
    │
    ▼
5️⃣  后端处理流程
    │
    ├─ 读取文件内容并分段
    │
    ├─ 遍历每个段落
    │   │
    │   ├─ 调用 GPT API
    │   │
    │   └─ 解析返回的 JSON 生成问答对
    │
    └─ 保存问答对到数据库
    │
    ▼
6️⃣  查看和管理问答对
    ├─ 查看详情、编辑内容
    ├─ 批量评分（调用模型）
    ├─ 筛选过滤（任务、文件、角色、评分）
    └─ 导出数据（CSV/JSON/JSONL）
```

## 项目结构

```
GenerateDataSet/
├── backend/
│   ├── app/
│   │   ├── api/          # API路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据库模型
│   │   ├── schemas/      # Pydantic模式
│   │   ├── services/     # 业务逻辑
│   │   └── utils/        # 工具函数
│   ├── requirements.txt
│   └── init_db.py
├── frontend/
│   ├── src/
│   │   ├── api/          # API调用
│   │   ├── components/   # 组件
│   │   ├── router/       # 路由
│   │   ├── store/        # 状态管理
│   │   └── views/        # 页面视图
│   ├── package.json
│   └── vite.config.js
├── uploads/              # 文件上传目录
└── logs/                 # 日志目录
```

## 快速开始

### 1. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 初始化数据库

```bash
cd backend
python init_db.py
```

这将创建：
- Root管理员账户 (用户名: root, 密码: root123)
- 5个预设生成角色
- 默认模型配置
- 3个默认提示词模板

### 3. 启动后端服务

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 安装前端依赖并启动

```bash
cd frontend
npm install
npm run dev
```

### 5. 访问应用

打开浏览器访问 http://localhost:3000

使用 root/root123 登录管理员账户。

## 默认账户

| 用户名 | 密码 | 角色 |
|--------|------|------|
| root | root123 | 管理员 |

## 提示词模板

提示词模板支持以下变量占位符：

| 占位符 | 说明 |
|--------|------|
| `{role_name}` | 角色名称 |
| `{role_description}` | 角色描述 |
| `{paragraph}` | 文本段落内容 |
| `{include_cot}` | 是否包含思维链（可选） |

### 默认模板

1. **默认模板**：通用的问答对生成模板
2. **详细模板**：生成带详细解释的问答对
3. **简洁模板**：生成简洁精准的问答对

创建任务时可选择使用哪个提示词模板，不选择则使用系统默认行为。

### 自定义模板示例

```
系统提示词：
你是一个专业的{role_name}，擅长回答关于{role_description}的问题。

用户提示词：
请根据以下文本生成问答对：

角色：{role_name}
角色描述：{role_description}

文本内容：
{paragraph}

{include_cot}

请以JSON格式返回。
```

## 配置说明

### 后端环境变量 (.env)

```bash
SECRET_KEY=your-secret-key
OPENAI_API_KEY=your-openai-api-key
ACCESS_TOKEN_EXPIRE_MINUTES=10080
MAX_FILE_SIZE=10485760
```

### 前端配置 (vite.config.js)

```javascript
proxy: {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true
  }
}
```

## 核心API端点

### 认证
| 方法 | 端点 | 说明 |
|------|------|------|
| POST | /api/v1/auth/register | 用户注册 |
| POST | /api/v1/auth/login | 用户登录 |
| GET | /api/v1/auth/me | 获取当前用户信息 |

### 文件管理
| 方法 | 端点 | 说明 |
|------|------|------|
| POST | /api/v1/files/upload | 上传文件 |
| GET | /api/v1/files/ | 获取文件列表 |
| GET | /api/v1/files/{id}/content | 获取文件内容 |
| DELETE | /api/v1/files/{id} | 删除文件 |

### 角色管理
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/roles/ | 获取角色列表 |
| POST | /api/v1/roles/ | 创建角色（管理员） |
| PUT | /api/v1/roles/{id} | 更新角色（管理员） |
| DELETE | /api/v1/roles/{id} | 删除角色（管理员） |
| POST | /api/v1/roles/batch-delete | 批量删除角色（管理员） |

### 模型配置
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/models/ | 获取模型列表 |
| POST | /api/v1/models/ | 创建模型配置（管理员） |
| PUT | /api/v1/models/{id} | 更新模型配置（管理员） |
| DELETE | /api/v1/models/{id} | 删除模型配置（管理员） |
| POST | /api/v1/models/batch-delete | 批量删除模型（管理员） |

### 提示词管理
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/prompts/ | 获取提示词模板列表 |
| POST | /api/v1/prompts/ | 创建提示词模板 |
| GET | /api/v1/prompts/{id} | 获取提示词模板详情 |
| PUT | /api/v1/prompts/{id} | 更新提示词模板 |
| DELETE | /api/v1/prompts/{id} | 删除提示词模板 |

### 任务管理
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/tasks/ | 获取任务列表 |
| POST | /api/v1/tasks/ | 创建任务（可选择提示词模板） |
| GET | /api/v1/tasks/{id} | 获取任务详情 |
| PUT | /api/v1/tasks/{id} | 更新任务 |
| DELETE | /api/v1/tasks/{id} | 删除任务 |
| POST | /api/v1/tasks/{id}/start | 启动任务 |
| POST | /api/v1/tasks/{id}/pause | 暂停任务 |
| POST | /api/v1/tasks/{id}/terminate | 终止任务 |
| GET | /api/v1/tasks/{id}/log | 获取任务日志 |

### 问答对管理
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/qa-pairs/ | 获取问答对列表 |
| PUT | /api/v1/qa-pairs/{id} | 更新问答对 |
| DELETE | /api/v1/qa-pairs/{id} | 删除问答对 |
| POST | /api/v1/qa-pairs/export | 导出问答对 |
| POST | /api/v1/qa-pairs/batch-score | 批量评分 |
| POST | /api/v1/qa-pairs/batch-delete | 批量删除 |

### 用户管理（管理员）
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/users/ | 获取用户列表 |
| PUT | /api/v1/users/{id} | 更新用户 |
| DELETE | /api/v1/users/{id} | 删除用户 |
| GET | /api/v1/users/count | 获取用户数量 |

### 操作日志
| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/v1/logs/ | 获取日志列表 |

## 数据导出

### 支持格式

| 格式 | 说明 | 适用场景 |
|------|------|----------|
| CSV | 逗号分隔值 | Excel打开、数据分析 |
| JSON | JSON对象数组 | 程序处理、API集成 |
| JSONL | 每行一个JSON对象 | 大规模数据处理、流式处理 |

### 导出字段

- 问题（question）
- 答案（answer）
- 思维链（chain_of_thought，可选）
- 来源文件ID（source_file_id）
- 段落位置（source_paragraph）
- 角色ID（role_id）
- 评分（rating）

## 安全说明

- 用户密码使用BCrypt加密存储
- API使用JWT Token认证
- 文件上传限制类型和大小
- 数据按用户权限隔离
- 管理员可查看所有用户数据

## 注意事项

1. 首次使用请先配置 OpenAI API Key
2. 建议定期备份数据库文件 `backend/database.db`
3. 上传文件大小默认限制为 10MB
4. 支持的文件格式：.txt, .pdf, .docx
5. 创建任务时可选择提示词模板，不选择则使用默认生成逻辑
6. 问答对评分功能需要配置有效的模型
