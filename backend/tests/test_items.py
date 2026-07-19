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
