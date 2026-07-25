from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import Item, Rental, User
from app.schemas import ItemCreate, ItemStatusUpdate, ItemWithOwnerResponse
from app.serializers import serialize_item

router = APIRouter(prefix="/api/items", tags=["items"])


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


@router.get("/", response_model=list[ItemWithOwnerResponse])
def list_items(
    category: Optional[str] = Query(default=None),
    keyword: Optional[str] = Query(default=None, max_length=20),
    item_type: str = Query(default="rent", alias="type"),
    owner_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """获取租赁或二手物品列表，支持按分类、关键词、类型和所有��筛选。"""
    """获取物品列表，支持筛选。同时自动归还已超期的租借。"""
    _auto_return_expired(db)
    query = db.query(Item).options(joinedload(Item.owner))

    if item_type not in ("rent", "secondhand", "all"):
        raise HTTPException(status_code=400, detail="type 参数必须是 rent、secondhand 或 all")

    if item_type in ("rent", "secondhand"):
        query = query.filter(Item.type == item_type)

    if category:
        query = query.filter(Item.category == category)

    if keyword:
        query = query.filter(Item.name.contains(keyword))

    if owner_id is not None:
        query = query.filter(Item.owner_id == owner_id)

    items = query.order_by(Item.created_at.desc()).all()
    return [serialize_item(item) for item in items]


@router.get("/{item_id}", response_model=ItemWithOwnerResponse)
def get_item_detail(item_id: int, db: Session = Depends(get_db)):
    """获取物品详情。"""
    _auto_return_expired(db)
    item = (
        db.query(Item)
        .options(joinedload(Item.owner))
        .filter(Item.id == item_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    return serialize_item(item, include_phone=True)


@router.put("/{item_id}", response_model=ItemWithOwnerResponse)
def update_item(
    item_id: int,
    update_in: ItemStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新物品状态，目前仅支持二手物品标记为已售出。"""
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该物品")

    # 租赁物品的状态由租借流程自动控制，禁止所有者手动修改，防止数据不一致
    if item.type != "secondhand":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该接口仅支持二手物品")

    if update_in.status not in ("available", "sold"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的状态值")

    # 已售出物品不允许再次上架，避免误操作和数据不一致
    if item.status == "sold":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="已售出物品不能再次上架")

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

    # 检查是否有进行中的租借申请
    active_rental = (
        db.query(Rental)
        .filter(Rental.item_id == item.id, Rental.status.in_(["pending", "active"]))
        .first()
    )
    if active_rental is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该物品有进行中的租借申请，无法删除")

    db.delete(item)
    db.commit()
    return None


@router.post("/maintenance/return-expired")
def return_expired_rentals(db: Session = Depends(get_db)):
    """手动触发归还所有超期租借（也可在管理后台调用）。"""
    count = _auto_return_expired(db)
    return {"returned": count}
