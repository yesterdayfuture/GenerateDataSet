import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import Task, TaskStatus, File, GenerationRole, ModelConfig, QAPair
from app.services.qa_generator import QAGenerator
from app.utils.file_utils import FileContentExtractor

class TaskExecutor:
    def __init__(self, db: Session, task_id: int):
        self.db = db
        self.task_id = task_id
        self.task = None

    def execute(self):
        self.task = self.db.query(Task).filter(Task.id == self.task_id).first()
        if not self.task:
            return

        if self.task.status != TaskStatus.RUNNING:
            return

        try:
            self._update_log("Starting task execution...\n")
            self._execute_task()
        except Exception as e:
            self.task.status = TaskStatus.FAILED
            self.task.error_message = str(e)
            self._update_log(f"Task failed: {str(e)}\n")
        finally:
            self.task.completed_at = datetime.utcnow()
            self.db.commit()

    def _execute_task(self):
        file_record = self.db.query(File).filter(File.id == self.task.file_id).first()
        if not file_record:
            self.task.status = TaskStatus.FAILED
            self.task.error_message = "File not found"
            return

        role = self.db.query(GenerationRole).filter(GenerationRole.id == self.task.role_id).first()
        if not role:
            self.task.status = TaskStatus.FAILED
            self.task.error_message = "Role not found"
            return

        model = self.db.query(ModelConfig).filter(ModelConfig.id == self.task.model_id).first()
        if not model:
            self.task.status = TaskStatus.FAILED
            self.task.error_message = "Model not found"
            return

        self._update_log(f"Extracting content from file: {file_record.original_filename}\n")
        content = FileContentExtractor.extract_text(file_record.file_path, file_record.file_type)
        paragraphs = FileContentExtractor.split_into_paragraphs(content)

        self.task.total_segments = len(paragraphs)
        self.db.commit()

        self._update_log(f"Split content into {len(paragraphs)} paragraphs\n")

        generator = QAGenerator(model)

        for idx, paragraph in enumerate(paragraphs):
            if self.task.status == TaskStatus.TERMINATED:
                self._update_log("Task terminated by user\n")
                return

            while self.task.status == TaskStatus.PAUSED:
                self._update_log("Task paused, waiting...\n")
                self.db.refresh(self.task)
                if self.task.status != TaskStatus.PAUSED:
                    break
                import time
                time.sleep(1)

            self._update_log(f"Processing paragraph {idx + 1}/{len(paragraphs)}...\n")

            try:
                qa_pairs = generator.generate_qa_pairs(
                    text=paragraph,
                    role=role,
                    generate_cot=self.task.generate_chain_of_thought,
                    num_pairs=3
                )

                for qa_data in qa_pairs:
                    qa_pair = QAPair(
                        question=qa_data.get('question', ''),
                        answer=qa_data.get('answer', ''),
                        chain_of_thought=qa_data.get('chain_of_thought'),
                        source_file_id=self.task.file_id,
                        source_paragraph=idx,
                        source_text=paragraph[:200] if len(paragraph) > 200 else paragraph,
                        role_id=self.task.role_id,
                        task_id=self.task.id,
                        creator_id=self.task.user_id
                    )
                    self.db.add(qa_pair)

                self.task.processed_segments = idx + 1
                self.task.progress = (idx + 1) / len(paragraphs) * 100
                self.db.commit()

            except Exception as e:
                self._update_log(f"Error processing paragraph {idx + 1}: {str(e)}\n")

        self.task.status = TaskStatus.COMPLETED
        self.task.progress = 100.0
        self._update_log("Task completed successfully!\n")

    def _update_log(self, message: str):
        if self.task.log_content is None:
            self.task.log_content = ""
        self.task.log_content += f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        self.db.commit()
