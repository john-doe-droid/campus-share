import os
from math import ceil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import Item, Rental, User
from app.schemas import ItemCreate, ItemResponsePrivate, ItemStatusUpdate, ItemWithOwnerResponse, PaginatedResponse
from app.serializers import serialize_item

router = APIRouter(prefix="/api/items", tags=["items"])

# 上传图片文件保存目录（与 upload.py 保持一致）
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "static" / "uploads"


def _delete_image_file(image_url: Optional[str]) -> None:
    """删除图片物理文件，文件不存在或删除失败时忽略错误。"""
    if not image_url:
        return
    filename = Path(image_url).name
    file_path = UPLOAD_DIR / filename
    try:
        if file_path.exists():
            os.remove(file_path)
    except OSError:
        pass


def _auto_return_expired(db: Session) -> int:
    """自动归还已超过结束日期的租借（在物品列表等高频接口中触发）。"""
    now = datetime.now(timezone.utc)
    expired_rentals = (
        db.query(Rental)
        .filter(Rental.status == "active", Rental.end_date < now)
        .all()
    )
    count = 0
    for rental in expired_rentals:
        rental.status = "returned"
        item = db.query(Item).filter(Item.id == rental.item_id).first()
        if item:
            item.status = "available"
            db.add(item)
        db.add(rental)
        count += 1
    if count:
        db.commit()
    return count


@router.post("/", response_model=ItemWithOwnerResponse)
def create_item(
    item_in: ItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """发布租赁或二手物品。"""
    new_item = Item(
        name=item_in.name,
        category=item_in.category,
        type=item_in.type,
        description=item_in.description,
        price=item_in.price,
        deposit=item_in.deposit if item_in.type == "rent" else 0,
        image_url=item_in.image_url,
        contact=item_in.contact,
        status="available",
        owner_id=current_user.id,
    )

    db.add(new_item)
    db.commit()
    db.refresh(new_item)

    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == new_item.id).first()
    return serialize_item(item)


@router.get("/", response_model=PaginatedResponse[ItemWithOwnerResponse])
def list_items(
    category: Optional[str] = Query(default=None),
    keyword: Optional[str] = Query(default=None, max_length=20),
    item_type: str = Query(default="rent", alias="type"),
    owner_id: Optional[int] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """获取物品列表，支持筛选和分页。"""
    _auto_return_expired(db)
    base_query = db.query(Item).options(joinedload(Item.owner))

    if item_type not in ("rent", "secondhand", "all"):
        raise HTTPException(status_code=400, detail="type 参数必须是 rent、secondhand 或 all")

    if item_type in ("rent", "secondhand"):
        base_query = base_query.filter(Item.type == item_type)

    if category:
        base_query = base_query.filter(Item.category == category)

    if keyword:
        base_query = base_query.filter(Item.name.contains(keyword))

    if owner_id is not None:
        base_query = base_query.filter(Item.owner_id == owner_id)

    total = base_query.count()
    total_pages = ceil(total / page_size) if total > 0 else 0

    items = base_query.order_by(Item.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [serialize_item(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/{item_id}", response_model=ItemResponsePrivate)
def get_item_detail(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取物品详情。仅物品所有者和租借者可查看邮箱号。"""
    _auto_return_expired(db)
    item = (
        db.query(Item)
        .options(joinedload(Item.owner))
        .filter(Item.id == item_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    include_phone = False
    # 物品所有者自己可以看到手机号
    if item.owner_id == current_user.id:
        include_phone = True
    else:
        # 该物品的租借申请人/承租者也可以看到手机号
        rental_exists = (
            db.query(Rental)
            .filter(Rental.item_id == item.id, Rental.borrower_id == current_user.id)
            .first()
            is not None
        )
        include_phone = rental_exists

    return serialize_item(item, include_phone=include_phone)


@router.put("/{item_id}", response_model=ItemWithOwnerResponse)
def update_item(
    item_id: int,
    update_in: ItemStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新二手物品的状态或图片地址，更换图片时会删除旧图片文件。"""
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该物品")

    # 租赁物品的状态由租借流程自动控制，禁止所有者手动修改，防止数据不一致
    if item.type != "secondhand":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该接口仅支持二手物品")

    # 已售出物品不允许再次上架，避免误操作和数据不一致
    if item.status == "sold" and update_in.status == "available":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="已售出物品不能再次上架")

    if update_in.status is None and update_in.image_url is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请求参数不能为空")

    if update_in.status is not None and update_in.status not in ("available", "sold"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的状态值")

    # 如果更换了图片，先删除旧图片物理文件
    if update_in.image_url is not None and update_in.image_url != item.image_url:
        _delete_image_file(item.image_url)
        item.image_url = update_in.image_url

    if update_in.status is not None:
        item.status = update_in.status

    db.add(item)
    db.commit()
    db.refresh(item)

    return serialize_item(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除物品，仅允许所有者删除且物品状态为 available。"""
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权删除该物品")

    if item.status != "available":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="只有可借状态的物品才能删除")

    # 检查是否有任何租赁记录（含已完成），有则禁止删除以保留历史
    any_rental = (
        db.query(Rental)
        .filter(Rental.item_id == item.id)
        .first()
    )
    if any_rental is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该物品已有租赁记录，为保留历史无法删除")

    # 删除数据库记录前先删除关联的图片文件
    _delete_image_file(item.image_url)

    db.delete(item)
    db.commit()
    return None


@router.post("/maintenance/return-expired")
def return_expired_rentals(db: Session = Depends(get_db)):
    """手动触发归还所有超期租借（也可在管理后台调用）。"""
    count = _auto_return_expired(db)
    return {"returned": count}
