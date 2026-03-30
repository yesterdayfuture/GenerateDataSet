from openai import OpenAI
from typing import List, Dict, Optional
from app.models.models import ModelConfig, GenerationRole

class QAGenerator:
    def __init__(self, model_config: ModelConfig):
        self.client = OpenAI(api_key=model_config.api_key)
        self.model_name = model_config.model_name
        self.temperature = model_config.temperature
        self.max_tokens = model_config.max_tokens

    def generate_qa_pairs(
        self,
        text: str,
        role: GenerationRole,
        generate_cot: bool = False,
        num_pairs: int = 3
    ) -> List[Dict[str, str]]:
        cot_instruction = "\n请为每个问题提供详细的思维链解释。" if generate_cot else ""

        prompt = f"""你是一个专业的问答对生成器，以{role.name}的视角从以下文本中生成问答对。
{role.description or ''}

文本内容：
{text}

请生成{num_pairs}对问答对，格式如下：
问题：[问题内容]
答案：[答案内容]{cot_instruction}

确保：
1. 问题清晰、具体，能够测试对文本内容的理解
2. 答案准确、完整，直接基于文本内容
3. 不同问题应该覆盖文本的不同方面"""

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "你是一个专业的问答对生成助手。"},
                {"role": "user", "content": prompt}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )

        content = response.choices[0].message.content
        return self._parse_response(content, generate_cot)

    def _parse_response(self, content: str, generate_cot: bool) -> List[Dict[str, str]]:
        qa_pairs = []
        current_qa = {}
        current_key = None

        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue

            if line.startswith('问题：') or line.startswith('Q：'):
                if current_qa:
                    qa_pairs.append(current_qa)
                    current_qa = {}
                current_key = 'question'
                current_qa[current_key] = line.split('：', 1)[1].strip()

            elif line.startswith('答案：') or line.startswith('A：'):
                current_key = 'answer'
                current_qa[current_key] = line.split('：', 1)[1].strip()

            elif line.startswith('思维链：') or line.startswith('CoT：') and generate_cot:
                current_key = 'chain_of_thought'
                current_qa[current_key] = line.split('：', 1)[1].strip()

            elif current_key == 'question' and '：' not in line:
                current_qa['question'] += ' ' + line

            elif current_key == 'answer' and '：' not in line:
                current_qa['answer'] += ' ' + line

            elif current_key == 'chain_of_thought' and '：' not in line:
                current_qa['chain_of_thought'] += ' ' + line

        if current_qa:
            qa_pairs.append(current_qa)

        return qa_pairs
