from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
with engine.connect() as conn:
    result = conn.execute(text("PRAGMA table_info(tasks)"))
    columns = [row[1] for row in result]
    if 'prompt_template_id' not in columns:
        conn.execute(text('ALTER TABLE tasks ADD COLUMN prompt_template_id INTEGER'))
        conn.commit()
        print('Added prompt_template_id column')
    else:
        print('Column already exists')

    result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='prompt_templates'"))
    if result.fetchone() is None:
        conn.execute(text('''
            CREATE TABLE prompt_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                system_prompt TEXT NOT NULL,
                user_prompt_template TEXT NOT NULL,
                is_default BOOLEAN DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        '''))
        conn.commit()
        print('Created prompt_templates table')
    else:
        print('Table prompt_templates already exists')
