import pytest


def test_register_success(client):
    """测试正常注册。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    response = client.post("/api/users/register", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["student_id"] == user_data["student_id"]
    assert data["name"] == user_data["name"]
    assert data["phone"] == user_data["phone"]
    assert "id" in data


def test_register_duplicate_student_id(client):
    """测试学号重复注册。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)

    duplicate = user_data.copy()
    duplicate["phone"] = "13800000002"
    response = client.post("/api/users/register", json=duplicate)
    assert response.status_code == 400
    assert "学号" in response.json()["detail"]


def test_register_duplicate_phone(client):
    """测试手机号重复注册。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)

    duplicate = user_data.copy()
    duplicate["student_id"] = "2025317000002"
    response = client.post("/api/users/register", json=duplicate)
    assert response.status_code == 400
    assert "手机号" in response.json()["detail"]


def test_register_weak_password(client):
    """测试密码强度不足。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "123456",
    }
    response = client.post("/api/users/register", json=user_data)
    assert response.status_code == 400
    assert "密码" in response.json()["detail"]


def test_login_success(client):
    """测试正确密码登录。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)

    response = client.post(
        "/api/users/login",
        json={"student_id": user_data["student_id"], "password": user_data["password"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    """测试错误密码登录。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)

    response = client.post(
        "/api/users/login",
        json={"student_id": user_data["student_id"], "password": "Wrong@123456"},
    )
    assert response.status_code == 401


def test_get_me_with_token(client, test_user_token):
    """测试携带 token 获取个人信息。"""
    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["student_id"] == "2025317000001"


def test_get_me_without_token(client):
    """测试未携带 token 获取个人信息。"""
    response = client.get("/api/users/me")
    assert response.status_code == 401


def test_login_sets_http_only_cookie(client):
    """测试登录成功后设置 HttpOnly Cookie。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)

    response = client.post(
        "/api/users/login",
        json={"student_id": user_data["student_id"], "password": user_data["password"]},
    )
    assert response.status_code == 200

    set_cookie = response.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie
    assert "HttpOnly" in set_cookie


def test_logout_blacklists_token(client):
    """测试登出后旧 token 进入黑名单，再次使用返回 401。"""
    user_data = {
        "student_id": "2025317000001",
        "name": "测试用户",
        "phone": "13800000001",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=user_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": user_data["student_id"], "password": user_data["password"]},
    )
    token = login_response.json()["access_token"]

    logout_response = client.post(
        "/api/users/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_response.status_code == 200

    me_response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 401


