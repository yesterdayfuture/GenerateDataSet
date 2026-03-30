import sys
sys.path.insert(0, '/Users/zhangtian/gitProject/GenerateDataSet/backend')

from app.core.database import engine, SessionLocal, Base
from app.core.security import get_password_hash
from app.models.models import User, UserRole, GenerationRole
from app.models.models import File, ModelConfig, QAPair, Task, OperationLog

def init_database():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

    db = SessionLocal()
    try:
        existing_root = db.query(User).filter(User.username == "root").first()
        if not existing_root:
            print("Creating root user...")
            root_user = User(
                username="root",
                email="root@example.com",
                hashed_password=get_password_hash("root123"),
                role=UserRole.ADMIN,
                is_active=True
            )
            db.add(root_user)
            db.commit()
            print("Root user created successfully!")
            print("Username: root")
            print("Password: root123")
        else:
            print("Root user already exists.")

        default_roles = [
            {"name": "普通用户", "description": "普通用户视角", "is_preset": True},
            {"name": "学生", "description": "学生视角，问题基础且具体", "is_preset": True},
            {"name": "数学老师", "description": "数学老师视角，问题深入且严谨", "is_preset": True},
            {"name": "程序员", "description": "程序员视角，关注技术实现和逻辑", "is_preset": True},
            {"name": "产品经理", "description": "产品经理视角，关注需求和用户体验", "is_preset": True},
        ]

        print("Creating default generation roles...")
        for role_data in default_roles:
            existing_role = db.query(GenerationRole).filter(GenerationRole.name == role_data["name"]).first()
            if not existing_role:
                role = GenerationRole(**role_data)
                db.add(role)

        db.commit()
        print("Default roles created successfully!")

        default_model = db.query(ModelConfig).filter(ModelConfig.name == "Default GPT-4").first()
        if not default_model:
            print("Creating default model config...")
            model = ModelConfig(
                name="Default GPT-4",
                description="Default OpenAI GPT-4 model configuration",
                model_type="openai",
                api_key="",
                model_name="gpt-4",
                temperature=0.7,
                max_tokens=2000,
                is_active=True
            )
            db.add(model)
            db.commit()
            print("Default model config created successfully!")

    except Exception as e:
        print(f"Error during initialization: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
    print("\nInitialization complete!")
