import os

# 确保测试环境有 SECRET_KEY，避免加载 .env 失败
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ.setdefault("CAMPUS_SHARE_TESTING", "1")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# 内存 SQLite 测试数据库，使用 StaticPool 让所有会话共享同一个连接
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """每个测试函数独立创建和销毁数据库表结构。"""
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """提供 FastAPI 测试客户端，使用与 fixture 同一个数据库会话。"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture(scope="function")
def test_user_token(client):
    """注册并登录一个测试用户，返回其访问令牌。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户A",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": user_data["student_id"], "password": user_data["password"]},
    )
    return login_response.json()["access_token"]
