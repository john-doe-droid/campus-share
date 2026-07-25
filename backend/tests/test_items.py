import pytest


def test_create_item_logged_in(client, test_user_token):
    """测试已登录用户发布物品。"""
    item_data = {
        "name": "测试物品",
        "category": "电子数码",
        "type": "rent",
        "description": "一个测试用的物品",
        "price": 10.0,
        "deposit": 100.0,
        "image_url": None,
        "contact": "test_wechat",
        "contact": "test123",
    }
    response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == item_data["name"]
    assert data["type"] == "rent"
    assert data["status"] == "available"
    assert "owner" in data
    assert data["owner"]["name"] == "测试用户A"


def test_create_item_not_logged_in(client):
    """测试未登录用户无法发布物品。"""
    item_data = {
        "name": "测试物品",
        "category": "电子数码",
        "type": "rent",
        "description": "一个测试用的物品",
        "price": 10.0,
        "deposit": 100.0,
    "contact": "test_wechat",
    }
    response = client.post("/api/items/", json=item_data)
    assert response.status_code == 401


def test_list_items_public(client, test_user_token):
    """测试公开访问物品列表。"""
    item_data = {
        "name": "公开测试物品",
        "category": "图书",
        "type": "rent",
        "description": "公开列表测试",
        "price": 5.0,
        "deposit": 50.0,
    "contact": "test_wechat",
    }
    client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )

    response = client.get("/api/items/?type=rent")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["name"] == "公开测试物品"
    assert "owner" in data[0]


def test_get_item_detail_exists(client, test_user_token):
    """测试获取存在的物品详情。"""
    item_data = {
        "name": "详情测试物品",
        "category": "运动器材",
        "type": "rent",
        "description": "详情测试",
        "price": 8.0,
        "deposit": 80.0,
    "contact": "test_wechat",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    response = client.get(f"/api/items/{item_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["name"] == item_data["name"]


def test_get_item_detail_not_exists(client):
    """测试获取不存在的物品详情。"""
    response = client.get("/api/items/99999")
    assert response.status_code == 404


def test_delete_item_owner(client, test_user_token):
    """测试所有者可以删除自己的物品。"""
    item_data = {
        "name": "待删除物品",
        "category": "图书",
        "type": "secondhand",
        "description": "删除测试",
        "price": 20.0,
        "deposit": 0.0,
    "contact": "test_wechat",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    response = client.delete(
        f"/api/items/{item_id}",
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 204

    # 验证已删除
    get_response = client.get(f"/api/items/{item_id}")
    assert get_response.status_code == 404


def test_delete_item_not_owner(client, test_user_token):
    """测试非所有者无法删除物品。"""
    item_data = {
        "name": "他人物品",
        "category": "图书",
        "type": "secondhand",
        "description": "权限测试",
        "price": 20.0,
        "deposit": 0.0,
    "contact": "test_wechat",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    # 注册另一个用户
    other_user_data = {
        "student_id": "2025317000003",
        "name": "测试用户C",
        "phone": "13800000003",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=other_user_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": other_user_data["student_id"], "password": other_user_data["password"]},
    )
    other_token = login_response.json()["access_token"]

    response = client.delete(
        f"/api/items/{item_id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


def test_list_items_by_owner(client, test_user_token):
    """测试按 owner_id 查询物品。"""
    # 创建两个不同所有者的物品
    item1_data = {
        "name": "用户A的物品",
        "category": "图书",
        "type": "rent",
        "description": "owner_id 测试",
        "price": 5.0,
        "deposit": 50.0,
    "contact": "test_wechat",
    }
    client.post(
        "/api/items/",
        json=item1_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )

    # 注册另一个用户并发布物品
    other_user_data = {
        "student_id": "2025317000004",
        "name": "测试用户D",
        "phone": "13800000004",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=other_user_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": other_user_data["student_id"], "password": other_user_data["password"]},
    )
    other_token = login_response.json()["access_token"]

    item2_data = {
        "name": "用户D的物品",
        "category": "图书",
        "type": "rent",
        "description": "owner_id 测试",
        "price": 8.0,
        "deposit": 80.0,
    "contact": "test_wechat",
    }
    client.post(
        "/api/items/",
        json=item2_data,
        headers={"Authorization": f"Bearer {other_token}"},
    )

    # 获取当前用户信息
    me_response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    user_id = me_response.json()["id"]

    # 按 owner_id 查询
    response = client.get(f"/api/items/?type=all&owner_id={user_id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert all(item["owner_id"] == user_id for item in data)
