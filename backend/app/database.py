import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# SQLite 数据库文件位置
# 本地开发：放在后端根目录（./campus_share.db）
# Vercel / Serverless：必须在可写目录（/tmp），否则会因为只读文件系统失败
if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
    SQLITE_DIR = "/tmp"
else:
    SQLITE_DIR = "."
SQLALCHEMY_DATABASE_URL = f"sqlite:///{SQLITE_DIR}/campus_share.db"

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
