from pathlib import Path

import pytest

from app.routers.items import UPLOAD_DIR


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
    items = data["items"]
    assert len(items) >= 1
    assert items[0]["name"] == "公开测试物品"
    assert "owner" in items[0]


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

    response = client.get(f"/api/items/{item_id}", headers={"Authorization": f"Bearer {test_user_token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["name"] == item_data["name"]


def test_get_item_detail_not_exists(client, test_user_token):
    """测试获取不存在的物品详情。"""
    response = client.get("/api/items/99999", headers={"Authorization": f"Bearer {test_user_token}"})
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
    get_response = client.get(f"/api/items/{item_id}", headers={"Authorization": f"Bearer {test_user_token}"})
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
    items = data["items"]
    assert len(items) >= 1
    assert all(item["owner_id"] == user_id for item in items)


def _write_test_image(filename: str, content: bytes) -> Path:
    """在上传目录中写入测试图片文件。"""
    path = UPLOAD_DIR / filename
    path.write_bytes(content)
    return path


def test_delete_item_removes_image(client, test_user_token):
    """测试删除物品时会同步删除关联的图片文件。"""
    image_path = _write_test_image("test_delete_image.png", b"\x89PNG\r\n\x1a\nfake")

    item_data = {
        "name": "带图删除物品",
        "category": "图书",
        "type": "secondhand",
        "description": "删除图片测试",
        "price": 20.0,
        "deposit": 0.0,
        "image_url": "/static/uploads/test_delete_image.png",
        "contact": "test123",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]
    assert image_path.exists()

    response = client.delete(
        f"/api/items/{item_id}",
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 204
    assert not image_path.exists()


def test_update_item_replaces_image(client, test_user_token):
    """测试更新二手物品图片时会删除旧图片文件。"""
    old_image_path = _write_test_image("test_old_image.png", b"\x89PNG\r\n\x1a\nold")
    new_image_path = _write_test_image("test_new_image.png", b"\x89PNG\r\n\x1a\nnew")

    item_data = {
        "name": "换图物品",
        "category": "图书",
        "type": "secondhand",
        "description": "换图测试",
        "price": 20.0,
        "deposit": 0.0,
        "image_url": "/static/uploads/test_old_image.png",
        "contact": "test123",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    response = client.put(
        f"/api/items/{item_id}",
        json={"image_url": "/static/uploads/test_new_image.png"},
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["image_url"] == "/static/uploads/test_new_image.png"
    assert not old_image_path.exists()

    # 清理新图片文件
    new_image_path.unlink(missing_ok=True)


def test_get_item_detail_non_owner_no_phone(client, test_user_token):
    """测试非所有者/非租借者访问物品详情时看不到卖家手机号。"""
    item_data = {
        "name": "隐私测试物品",
        "category": "图书",
        "type": "rent",
        "description": "手机号隐私测试",
        "price": 10.0,
        "deposit": 50.0,
        "contact": "test123",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    # 用另一个用户登录查看（不是所有者，也不是租借者）
    client.post("/api/users/register", json={
        "student_id": "2025317000099",
        "name": "路人",
        "phone": "13900000099",
        "password": "Test@123456",
    })
    login_resp = client.post("/api/users/login", json={
        "student_id": "2025317000099",
        "password": "Test@123456",
    })
    other_token = login_resp.json()["access_token"]

    response = client.get(f"/api/items/{item_id}", headers={"Authorization": f"Bearer {other_token}"})
    assert response.status_code == 200
    data = response.json()
    assert "owner" in data
    assert data["owner"].get("phone") is None


def test_get_item_detail_owner_can_see_phone(client, test_user_token):
    """测试物品所有者访问详情时可以看到自己手机号。"""
    item_data = {
        "name": "所有者看手机号",
        "category": "图书",
        "type": "rent",
        "description": "所有者手机号测试",
        "price": 10.0,
        "deposit": 50.0,
        "contact": "test123",
    }
    create_response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    item_id = create_response.json()["id"]

    response = client.get(
        f"/api/items/{item_id}",
        headers={"Authorization": f"Bearer {test_user_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "owner" in data
    assert data["owner"]["phone"] == "13800000001"
