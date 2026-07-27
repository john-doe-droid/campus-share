from sqlalchemy import event


def test_items_list_uses_single_query(client, test_user_token):
    """验证物品列表接口通过 joinedload 避免 N+1 查询。"""
    # 发布 3 个物品
    for i in range(3):
        client.post(
            "/api/items/",
            json={
                "name": f"物品{i}",
                "category": "图书",
                "type": "rent",
                "description": "N+1 测试",
                "price": 5.0,
                "deposit": 50.0,
            "contact": "test_wechat",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

    query_count = {"count": 0}

    def count_queries(conn, cursor, statement, parameters, context, executemany):
        query_count["count"] += 1

    # 监听测试引擎的 before_cursor_execute 事件
    from tests.conftest import test_engine

    event.listen(test_engine, "before_cursor_execute", count_queries)
    try:
        response = client.get("/api/items/?type=rent")
        assert response.status_code == 200
        assert len(response.json()["items"]) == 3
    finally:
        event.remove(test_engine, "before_cursor_execute", count_queries)

    # 分页后：自动归还 + COUNT + items（仍无 N+1）
    assert query_count["count"] == 3


def test_rentals_my_avoids_item_n_plus_one(client, test_user_token):
    """验证我的租借接口中物品及所有者信息通过 joinedload 加载，不随记录数线性增长。"""
    # 发布 3 个物品
    item_ids = []
    for i in range(3):
        item_response = client.post(
            "/api/items/",
            json={
                "name": f"我的租借物品{i}",
                "category": "图书",
                "type": "rent",
                "description": "N+1 测试",
                "price": 5.0,
                "deposit": 50.0,
            "contact": "test_wechat",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        item_ids.append(item_response.json()["id"])

    # 用户 B 申请租借这 3 个物品
    borrower_data = {
        "student_id": "2025317000002",
        "name": "测试用户B",
        "phone": "13800000002",
        "password": "Test@123456",
    }
    client.post("/api/users/register", json=borrower_data)
    login_response = client.post(
        "/api/users/login",
        json={"student_id": borrower_data["student_id"], "password": borrower_data["password"]},
    )
    borrower_token = login_response.json()["access_token"]

    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    for item_id in item_ids:
        client.post(
            "/api/rentals/",
            json={
                "item_id": item_id,
                "start_date": (now + timedelta(days=1)).isoformat(),
                "end_date": (now + timedelta(days=3)).isoformat(),
            },
            headers={"Authorization": f"Bearer {borrower_token}"},
        )

    query_count = {"count": 0}

    def count_queries(conn, cursor, statement, parameters, context, executemany):
        query_count["count"] += 1

    from tests.conftest import test_engine

    event.listen(test_engine, "before_cursor_execute", count_queries)
    try:
        response = client.get(
            "/api/rentals/my",
            headers={"Authorization": f"Bearer {borrower_token}"},
        )
        assert response.status_code == 200
        assert len(response.json()) == 3
    finally:
        event.remove(test_engine, "before_cursor_execute", count_queries)

    # 未优化时：auth + rentals + 3 items + 3 owners + 3 reviews = 11 条
    # 优化后：auth + rentals（join items/owners）+ 3 reviews = 5 条
    # 因此查询总数应小于 3 条记录对应的未优化数量（至少 7 条）
    assert query_count["count"] < 7
