from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
with engine.connect() as conn:
    result = conn.execute(text("SELECT COUNT(*) FROM prompt_templates"))
    count = result.scalar()
    if count == 0:
        conn.execute(text('''
            INSERT INTO prompt_templates (name, description, system_prompt, user_prompt_template, is_default, is_active)
            VALUES
            ('默认模板', '通用的问答对生成模板', '你是一个专业的问答对生成助手。请根据给定的文本和角色信息生成高质量的问答对。', '请根据以下信息生成问答对：

角色：{role_name}
角色描述：{role_description}

文本内容：
{paragraph}

请生成一个问答对，要求问题简洁明了，答案准确完整。', 1, 1),
            ('详细模板', '生成更详细答案的模板，包含解释性内容', '你是一个专业的教育助手，擅长生成带有详细解释的问答对。', '请作为{role_name}，根据以下文本生成问答对：

角色描述：{role_description}

文本内容：
{paragraph}

要求：
1. 问题应该涵盖文本的核心内容
2. 答案应该详细且易于理解
3. 如果适用，添加相关的解释说明{include_cot}', 0, 1),
            ('简洁模板', '生成简洁问答对的模板', '你是一个高效的问答对生成助手，擅长生成简洁精准的问答对。', '文本：{paragraph}
角色：{role_name}（{role_description}）

请生成一个简洁的问答对。', 0, 1)
        '''))
        conn.commit()
        print('Added 3 default prompt templates')
    else:
        print(f'Table already has {count} records')
