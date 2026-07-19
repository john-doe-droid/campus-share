from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# SQLite 数据库文件放在后端根目录下
SQLALCHEMY_DATABASE_URL = "sqlite:///./campus_share.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """为 FastAPI 依赖注入提供数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
