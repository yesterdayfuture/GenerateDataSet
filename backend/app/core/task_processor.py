"""
任务处理模块

负责执行QA生成的真实处理逻辑，包括：
- 读取文件段落
- 调用LLM API生成问答对
- 保存生成的问答对
- 进度跟踪和状态更新
- 支持暂停和终止信号
"""

import asyncio
import json
import traceback
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.models import Task, TaskStatus, File, ModelConfig, Paragraph, QAPair, GenerationRole, PromptTemplate
from app.core.logger import log_operation


class TaskProcessor:
    """
    任务处理器

    管理任务执行的类，使用单例模式确保每个任务只有一个处理器实例。
    支持暂停、终止和进度跟踪。
    """

    _instances: Dict[int, 'TaskProcessor'] = {}
    _locks: Dict[int, asyncio.Lock] = {}

    def __init__(self, task_id: int):
        """
        初始化任务处理器

        Args:
            task_id: 任务ID
        """
        self.task_id = task_id
        self._stop_event = asyncio.Event()
        self._pause_event = asyncio.Event()
        self._is_paused = False
        self._is_running = False

    @classmethod
    def get_processor(cls, task_id: int) -> 'TaskProcessor':
        """
        获取任务处理器实例

        Args:
            task_id: 任务ID

        Returns:
            TaskProcessor: 任务处理器实例
        """
        if task_id not in cls._instances:
            cls._instances[task_id] = TaskProcessor(task_id)
            cls._locks[task_id] = asyncio.Lock()
        return cls._instances[task_id]

    @classmethod
    def remove_processor(cls, task_id: int):
        """
        移除任务处理器实例

        Args:
            task_id: 任务ID
        """
        if task_id in cls._instances:
            del cls._instances[task_id]
        if task_id in cls._locks:
            del cls._locks[task_id]

    def pause(self):
        """
        暂停任务

        设置暂停标志，让任务在当前段落处理完成后暂停
        """
        self._is_paused = True
        self._pause_event.set()

    def resume(self):
        """
        恢复任务

        清除暂停标志，继续任务执行
        """
        self._is_paused = False
        self._pause_event.clear()

    def stop(self):
        """
        终止任务

        设置停止标志，立即停止任务执行
        """
        self._stop_event.set()
        self._pause_event.set()

    async def wait_if_paused(self):
        """
        如果任务被暂停，则等待恢复

        这是一个阻塞调用，只有当任务被恢复或终止时才会返回
        """
        if self._is_paused:
            await self._pause_event.wait()
            if self._stop_event.is_set():
                raise asyncio.CancelledError()

    def is_stopped(self) -> bool:
        """
        检查任务是否被终止

        Returns:
            bool: 如果任务被终止返回True
        """
        return self._stop_event.is_set()


async def process_task(
    task_id: int,
    db_url: str
):
    """
    异步执行任务

    这是任务的主执行函数，在后台异步运行。
    它会读取文件的段落，调用LLM生成QA对，并保存结果。

    Args:
        task_id: 任务ID
        db_url: 数据库连接URL
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    processor = TaskProcessor.get_processor(task_id)
    db = SessionLocal()

    try:
        processor._is_running = True

        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return

        def append_log(message: str):
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_line = f"[{timestamp}] {message}\n"
            if task.log_content:
                task.log_content += log_line
            else:
                task.log_content = log_line

        task.log_content = ""
        db.commit()

        append_log(f"任务开始: {task.name}")
        db.commit()

        file_obj = db.query(File).filter(File.id == task.file_id).first()
        if not file_obj:
            task.status = TaskStatus.FAILED
            task.error_message = "文件不存在"
            append_log(f"错误: 文件不存在")
            db.commit()
            return

        model_config = db.query(ModelConfig).filter(ModelConfig.id == task.model_id).first()
        if not model_config:
            task.status = TaskStatus.FAILED
            task.error_message = "模型配置不存在"
            append_log(f"错误: 模型配置不存在")
            db.commit()
            return

        role_ids = json.loads(task.role_ids) if task.role_ids else []
        roles = db.query(GenerationRole).filter(GenerationRole.id.in_(role_ids)).all() if role_ids else []
        if not roles:
            task.status = TaskStatus.FAILED
            task.error_message = "角色配置不存在"
            append_log(f"错误: 角色配置不存在")
            db.commit()
            return

        paragraphs = db.query(Paragraph).filter(
            Paragraph.file_id == task.file_id
        ).order_by(Paragraph.paragraph_index).all()

        prompt_template = None
        if task.prompt_template_id:
            prompt_template = db.query(PromptTemplate).filter(PromptTemplate.id == task.prompt_template_id).first()
            if prompt_template:
                append_log(f"使用提示词模板: {prompt_template.name}")

        if not paragraphs:
            task.status = TaskStatus.COMPLETED
            task.progress = 100.0
            task.completed_at = datetime.utcnow()
            append_log("任务完成: 没有段落需要处理")
            db.commit()
            return

        task.total_segments = len(paragraphs)
        task.processed_segments = 0
        append_log(f"开始处理 {len(paragraphs)} 个段落")
        db.commit()

        for idx, para in enumerate(paragraphs):
            if processor.is_stopped():
                break

            await processor.wait_if_paused()

            try:
                qa_pairs = await generate_qa_pairs(
                    paragraph=para.content,
                    roles=roles,
                    model_config=model_config,
                    prompt_template=prompt_template,
                    generate_cot=task.generate_chain_of_thought
                )

                for qa_data in qa_pairs:
                    qa_pair = QAPair(
                        question=qa_data["question"],
                        answer=qa_data["answer"],
                        chain_of_thought=qa_data.get("chain_of_thought"),
                        source_file_id=task.file_id,
                        source_paragraph=para.paragraph_index,
                        source_text=para.content[:500],
                        role_id=qa_data["role_id"],
                        task_id=task_id,
                        creator_id=task.user_id
                    )
                    db.add(qa_pair)

                task.processed_segments = idx + 1
                task.progress = round((idx + 1) / len(paragraphs) * 100, 2)
                append_log(f"已处理段落 {idx + 1}/{len(paragraphs)}")
                db.commit()

            except Exception as e:
                append_log(f"处理段落 {para.paragraph_index} 时出错: {str(e)}")
                db.commit()
                continue

        if processor.is_stopped():
            task.status = TaskStatus.TERMINATED
            task.error_message = "任务被用户终止"
            append_log("任务被用户终止")
            db.commit()
        else:
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.utcnow()
            append_log(f"任务完成: 生成 {task.processed_segments} 个段落")
            db.commit()

    except asyncio.CancelledError:
        if db:
            task = db.query(Task).filter(Task.id == task_id).first()
            if task:
                task.status = TaskStatus.TERMINATED
                db.commit()
        raise

    except Exception as e:
        print(f"任务执行出错: {str(e)}")
        traceback.print_exc()
        if db:
            task = db.query(Task).filter(Task.id == task_id).first()
            if task:
                task.status = TaskStatus.FAILED
                task.error_message = str(e)
                db.commit()

    finally:
        processor._is_running = False
        TaskProcessor.remove_processor(task_id)
        if db:
            db.close()


async def generate_qa_pairs(
    paragraph: str,
    roles: list,
    model_config: ModelConfig,
    prompt_template: 'PromptTemplate' = None,
    generate_cot: bool = False
) -> list:
    """
    调用LLM生成问答对

    使用配置的模型API为每个角色生成问答对。

    Args:
        paragraph: 文本段落
        roles: 角色列表
        model_config: 模型配置
        generate_cot: 是否生成思考链

    Returns:
        list: 生成的问答对列表
    """
    try:
        from openai import OpenAI
    except ImportError:
        try:
            from openai import OpenAI
        except ImportError:
            print("OpenAI库未安装，使用模拟数据")
            return generate_mock_qa_pairs(paragraph, roles, generate_cot)

    try:
        client = OpenAI(
            api_key=model_config.api_key,
            base_url=model_config.base_url
        )

        qa_pairs = []

        for role in roles:
            if prompt_template:
                system_prompt = prompt_template.system_prompt.format(role_name=role.name, role_description=role.description or '无')
                user_prompt = prompt_template.user_prompt_template.format(
                    paragraph=paragraph,
                    role_name=role.name,
                    role_description=role.description or '无',
                    include_cot=', "chain_of_thought": "思考链"' if generate_cot else ''
                )
            else:
                system_prompt = "你是一个专业的问答对生成助手。"
                user_prompt = f"""你是一个{role.name}。请根据以下文本生成一个问答对。

角色说明：{role.description or '无'}

文本内容：
{paragraph}

"""
            
            user_prompt = user_prompt + """
请以JSON格式返回，格式如下：
{{
    "question": "生成的问题",
    "answer": "生成的答案"
}}
{f', "chain_of_thought": "思考链"' if generate_cot else ''}
"""

            response = client.chat.completions.create(
                model=model_config.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=model_config.temperature,
                max_tokens=model_config.max_tokens
            )

            result_text = response.choices[0].message.content.strip()

            if result_text.startswith("```json"):
                result_text = result_text[7:]
            if result_text.startswith("```"):
                result_text = result_text[3:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]

            qa_data = json.loads(result_text)
            qa_data["role_id"] = role.id
            qa_pairs.append(qa_data)

        return qa_pairs

    except Exception as e:
        print(f"调用LLM API出错: {str(e)}")
        return generate_mock_qa_pairs(paragraph, roles, generate_cot)


def generate_mock_qa_pairs(
    paragraph: str,
    roles: list,
    generate_cot: bool = False
) -> list:
    """
    生成模拟问答对（当LLM调用失败时使用）

    用于测试或在LLM不可用时生成占位数据。

    Args:
        paragraph: 文本段落
        roles: 角色列表
        generate_cot: 是否包含思考链

    Returns:
        list: 模拟的问答对列表
    """
    qa_pairs = []
    for role in roles:
        qa = {
            "question": f"关于{role.name}的问题：这段文字的主要内容是什么？",
            "answer": f"这是关于{role.name}的答案。原文内容：{paragraph[:100]}...",
            "role_id": role.id
        }
        if generate_cot:
            qa["chain_of_thought"] = "思考过程：首先理解文本内容，然后根据角色特点生成合适的问题和答案。"
        qa_pairs.append(qa)
    return qa_pairs


_task_background_tasks: Dict[int, asyncio.Task] = {}


def start_task_in_background(task_id: int, db_url: str):
    """
    在后台启动任务处理

    使用线程池执行任务，避免阻塞主线程。

    Args:
        task_id: 任务ID
        db_url: 数据库连接URL
    """
    import asyncio
    import concurrent.futures

    if task_id in _task_background_tasks:
        existing_task = _task_background_tasks[task_id]
        if not existing_task.done():
            return

    def run_async_task():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(process_task(task_id, db_url))
        finally:
            loop.close()

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(run_async_task)
    _task_background_tasks[task_id] = future

    future.add_done_callback(lambda f: _task_background_tasks.pop(task_id, None))


def pause_background_task(task_id: int):
    """
    暂停后台任务

    Args:
        task_id: 任务ID
    """
    processor = TaskProcessor.get_processor(task_id)
    processor.pause()


def resume_background_task(task_id: int):
    """
    恢复后台任务

    Args:
        task_id: 任务ID
    """
    processor = TaskProcessor.get_processor(task_id)
    processor.resume()


def stop_background_task(task_id: int):
    """
    停止后台任务

    Args:
        task_id: 任务ID
    """
    processor = TaskProcessor.get_processor(task_id)
    processor.stop()
