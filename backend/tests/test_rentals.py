from datetime import datetime, timedelta, timezone

import pytest


def _register_and_login(client, student_id, phone, password="Test@123456"):
    """辅助函数：注册并登录用户，返回访问令牌。"""
    user_data = {
        "student_id": student_id,
        "name": f"用户{student_id[-4:]}",
        "phone": phone,
        "password": password,
    }
    client.post("/api/users/register", json=user_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": student_id, "password": password},
    )
    return login_response.json()["access_token"]


def _create_item(client, token, name="可租借物品"):
    """辅助函数：发布租赁物品，返回物品 ID。"""
    item_data = {
        "name": name,
        "category": "电子数码",
        "type": "rent",
        "description": "测试租借流程",
        "price": 10.0,
        "deposit": 100.0,
    "contact": "test_wechat",
    }
    response = client.post(
        "/api/items/",
        json=item_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    return response.json()["id"]


def test_rental_flow_success(client):
    """测试完整租借流程：发布、申请、同意、归还、评价。"""
    # 1. 用户 A 发布物品
    owner_token = _register_and_login(client, "2025317000001", "13800000001")
    item_id = _create_item(client, owner_token, name="流程测试物品")

    # 2. 用户 B 申请租借
    borrower_token = _register_and_login(client, "2025317000002", "13800000002")
    now = datetime.now(timezone.utc)
    rental_data = {
        "item_id": item_id,
        "start_date": (now + timedelta(days=1)).isoformat(),
        "end_date": (now + timedelta(days=3)).isoformat(),
    }
    apply_response = client.post(
        "/api/rentals/",
        json=rental_data,
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert apply_response.status_code == 200
    rental_id = apply_response.json()["id"]
    assert apply_response.json()["status"] == "pending"

    # 3. 用户 A 同意申请
    approve_response = client.put(
        f"/api/rentals/{rental_id}/approve",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "active"
    assert approve_response.json()["item"]["status"] == "rented"

    # 4. 用户 B 归还物品
    return_response = client.put(
        f"/api/rentals/{rental_id}/return",
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert return_response.status_code == 200
    assert return_response.json()["status"] == "returned"
    assert return_response.json()["item"]["status"] == "available"

    # 5. 用户 B 评价用户 A
    review_data = {
        "rental_id": rental_id,
        "reviewee_id": approve_response.json()["item"]["owner_id"],
        "rating": 5,
        "comment": "物品很新，沟通顺畅",
    }
    review_response = client.post(
        "/api/reviews/",
        json=review_data,
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert review_response.status_code == 200
    assert review_response.json()["rating"] == 5
    assert review_response.json()["comment"] == "物品很新，沟通顺畅"

    # 验证用户 A 的信用分增加
    owner_info = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert owner_info.json()["credit_score"] == 102


def test_apply_rental_not_owner(client):
    """测试用户不能租借自己的物品。"""
    owner_token = _register_and_login(client, "2025317000001", "13800000001")
    item_id = _create_item(client, owner_token, name="自借测试物品")

    now = datetime.now(timezone.utc)
    rental_data = {
        "item_id": item_id,
        "start_date": (now + timedelta(days=1)).isoformat(),
        "end_date": (now + timedelta(days=3)).isoformat(),
    }
    response = client.post(
        "/api/rentals/",
        json=rental_data,
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert response.status_code == 400


def test_return_not_active(client):
    """测试只有进行中的租借可以归还。"""
    owner_token = _register_and_login(client, "2025317000001", "13800000001")
    item_id = _create_item(client, owner_token, name="归还状态测试物品")

    borrower_token = _register_and_login(client, "2025317000002", "13800000002")
    now = datetime.now(timezone.utc)
    rental_data = {
        "item_id": item_id,
        "start_date": (now + timedelta(days=1)).isoformat(),
        "end_date": (now + timedelta(days=3)).isoformat(),
    }
    apply_response = client.post(
        "/api/rentals/",
        json=rental_data,
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    rental_id = apply_response.json()["id"]

    # 未同意就归还，应当失败
    response = client.put(
        f"/api/rentals/{rental_id}/return",
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert response.status_code == 400


def test_borrower_can_see_owner_phone(client):
    """测试租借申请人访问物品详情时可以看到卖家手机号。"""
    owner_token = _register_and_login(client, "2025317000001", "13800000001")
    item_id = _create_item(client, owner_token, name="手机号可见测试物品")

    borrower_token = _register_and_login(client, "2025317000002", "13800000002")
    now = datetime.now(timezone.utc)
    rental_data = {
        "item_id": item_id,
        "start_date": (now + timedelta(days=1)).isoformat(),
        "end_date": (now + timedelta(days=3)).isoformat(),
    }
    apply_response = client.post(
        "/api/rentals/",
        json=rental_data,
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert apply_response.status_code == 200

    detail_response = client.get(
        f"/api/items/{item_id}",
        headers={"Authorization": f"Bearer {borrower_token}"},
    )
    assert detail_response.status_code == 200
    data = detail_response.json()
    assert "owner" in data
    assert data["owner"]["phone"] == "13800000001"
