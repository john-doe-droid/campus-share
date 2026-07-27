from pathlib import Path

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads"


def _png_bytes(size: int = 1024) -> bytes:
    """生成带有 PNG 文件头的测试字节。"""
    return b"\x89PNG\r\n\x1a\n" + b"a" * (size - 8)


def _create_item_with_image(client, token, filename: str, image_size: int = 1024):
    """发布一个带图片的物品，并在上传目录创建对应文件。"""
    image_path = UPLOAD_DIR / filename
    image_path.write_bytes(_png_bytes(image_size))
    response = client.post(
        "/api/items/",
        json={
            "name": f"图片物品_{filename}",
            "category": "图书",
            "type": "secondhand",
            "price": 1.0,
            "deposit": 0.0,
            "image_url": f"/static/uploads/{filename}",
            "contact": "test",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    return image_path


def test_upload_image_count_limit(client, test_user_token):
    """测试每个用户最多上传 50 张图片，第 51 张应被拒绝。"""
    created_paths = []
    for i in range(50):
        path = _create_item_with_image(client, test_user_token, f"count_limit_{i}.png")
        created_paths.append(path)

    try:
        response = client.post(
            "/api/upload/",
            files={"file": ("test.png", _png_bytes(1024), "image/png")},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert response.status_code == 400
        assert "最多上传 50 张" in response.json()["detail"]
    finally:
        for path in created_paths:
            path.unlink(missing_ok=True)


def test_upload_image_total_size_limit(client, test_user_token, monkeypatch):
    """测试图片总容量限制，通过 monkeypatch 降低上限以便快速验证。"""
    monkeypatch.setattr("app.routers.upload.MAX_TOTAL_IMAGE_SIZE", 10 * 1024)

    existing_path = _create_item_with_image(client, test_user_token, "size_limit_8k.png", 8192)

    try:
        response = client.post(
            "/api/upload/",
            files={"file": ("test.png", _png_bytes(5120), "image/png")},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert response.status_code == 400
        assert "总容量不能超过 100MB" in response.json()["detail"]
    finally:
        existing_path.unlink(missing_ok=True)
