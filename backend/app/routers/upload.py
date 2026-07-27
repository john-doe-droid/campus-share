import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Item, User

router = APIRouter(prefix="/api/upload", tags=["upload"])

# 允许上传的图片 MIME 类型
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png"}
# 允许的文件扩展名
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
# 最大文件大小 5MB
MAX_FILE_SIZE = 5 * 1024 * 1024
# 每个用户最多上传图片数量
MAX_IMAGES_PER_USER = 50
# 每个用户图片总容量上限 100MB
MAX_TOTAL_IMAGE_SIZE = 100 * 1024 * 1024

# 图片文件头魔数，用于防止伪造扩展名上传恶意文件
IMAGE_MAGICS = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
}


def get_upload_dir() -> Path:
    """获取上传文件保存目录。"""
    upload_dir = Path(__file__).resolve().parent.parent.parent / "static" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def _detect_image_type(header: bytes) -> str | None:
    """根据文件头魔数检测图片类型。"""
    for content_type, magics in IMAGE_MAGICS.items():
        if any(header.startswith(magic) for magic in magics):
            return content_type
    return None


@router.post("/")
def upload_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传图片接口，仅支持 jpg/jpeg/png，大小不超过 5MB，并限制用户总数量和总容量。"""
    # 检查该用户已上传图片数量
    image_count = (
        db.query(Item)
        .filter(
            Item.owner_id == current_user.id,
            Item.image_url != "",
            Item.image_url.isnot(None),
        )
        .count()
    )
    if image_count >= MAX_IMAGES_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="每个用户最多上传 50 张图片",
        )

    # 校验文件类型声明
    content_type = file.content_type or ""
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 jpg/png 格式",
        )

    # 校验文件扩展名
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 jpg/png 格式",
        )

    # 读取文件头并校验魔数，防止伪造图片格式
    file.file.seek(0)
    header = file.file.read(8)
    detected_type = _detect_image_type(header)
    if detected_type is None or detected_type != content_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件内容不是有效的 jpg/png 图片",
        )

    # 限制单次读取量，避免超大文件一次性载入内存导致 OOM
    file.file.seek(0)
    contents = file.file.read(MAX_FILE_SIZE + 1)
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="图片大小不能超过 5MB",
        )

    # 计算该用户已上传图片占用的总容量，包含本次上传后不能超过上限
    upload_dir = get_upload_dir()
    user_items = (
        db.query(Item)
        .filter(
            Item.owner_id == current_user.id,
            Item.image_url != "",
            Item.image_url.isnot(None),
        )
        .all()
    )
    total_size = 0
    for item in user_items:
        existing_path = upload_dir / Path(item.image_url).name
        if existing_path.exists():
            total_size += existing_path.stat().st_size
    if total_size + len(contents) > MAX_TOTAL_IMAGE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="图片总容量不能超过 100MB",
        )

    # 生成唯一文件名并保存
    unique_name = f"{uuid4().hex}{ext}"
    file_path = upload_dir / unique_name
    with open(file_path, "wb") as buffer:
        buffer.write(contents)

    return {"url": f"/static/uploads/{unique_name}"}
