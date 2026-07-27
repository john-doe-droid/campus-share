import os

from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# SQLite 数据库文件位置
# 本地开发：放在后端根目录（./campus_share.db）
# Vercel / Serverless：必须在可写目录（/tmp），否则会因为只读文件系统失败
if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
    SQLITE_DIR = "/tmp"
else:
    SQLITE_DIR = "."
SQLALCHEMY_DATABASE_URL = f"sqlite:///{SQLITE_DIR}/campus_share.db"

# SQLite 在高并发写入时容易出现"database is locked"错误。
# 短期可通过增大超时和静态连接池缓解；长期建议迁移到 PostgreSQL 以支撑高并发。
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30},
    poolclass=StaticPool,  # 单进程部署时复用同一连接，减少锁定竞争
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
