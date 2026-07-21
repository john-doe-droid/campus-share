from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import Item, Rental, Review, User
from app.schemas import RentalCreate, RentalDetailResponse, RentalRequestResponse

router = APIRouter(prefix="/api/rentals", tags=["rentals"])


def to_naive_utc(dt: datetime) -> datetime:
    """将带时区日期时间统一转换为 UTC 后去掉时区，便于数据库存储。"""
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def serialize_item(item: Item) -> dict:
    return {
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "type": item.type,
        "description": item.description,
        "price": item.price,
        "deposit": item.deposit,
        "image_url": item.image_url,
        "status": item.status,
        "owner_id": item.owner_id,
        "created_at": item.created_at,
        "owner": {
            "id": item.owner.id,
            "name": item.owner.name,
            "credit_score": item.owner.credit_score,
            "phone": item.owner.phone,
        },
    }


def serialize_rental(rental: Rental, item: Item, has_reviewed: bool = False) -> dict:
    return {
        "id": rental.id,
        "item_id": rental.item_id,
        "borrower_id": rental.borrower_id,
        "start_date": rental.start_date,
        "end_date": rental.end_date,
        "status": rental.status,
        "created_at": rental.created_at,
        "has_reviewed": has_reviewed,
        "item": serialize_item(item),
    }


def serialize_request(rental: Rental, item: Item, borrower: User) -> dict:
    data = serialize_rental(rental, item)
    data["borrower"] = {
        "id": borrower.id,
        "name": borrower.name,
        "student_id": borrower.student_id,
        "credit_score": borrower.credit_score,
    }
    return data


@router.post("/", response_model=RentalDetailResponse)
def apply_rent(
    rental_in: RentalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """申请租借物品，写入场景不使用 joinedload。"""
    item = db.query(Item).filter(Item.id == rental_in.item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.type != "rent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该物品不是租赁物品")

    if item.status != "available":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该物品当前不可租借")

    if item.owner_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能租借自己的物品")

    now = datetime.now(timezone.utc)
    if rental_in.start_date < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="开始日期不能早于当前时间")

    if rental_in.end_date <= rental_in.start_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="结束日期必须晚于开始日期")

    existing_rental = (
        db.query(Rental)
        .filter(
            Rental.item_id == item.id,
            Rental.status.in_(["pending", "active"]),
            Rental.start_date < to_naive_utc(rental_in.end_date),
            Rental.end_date > to_naive_utc(rental_in.start_date),
        )
        .first()
    )
    if existing_rental is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该物品已有进行中的租借申请")

    rental = Rental(
        item_id=item.id,
        borrower_id=current_user.id,
        start_date=to_naive_utc(rental_in.start_date),
        end_date=to_naive_utc(rental_in.end_date),
        status="pending",
    )

    db.add(rental)
    db.commit()
    db.refresh(rental)
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item.id).first()

    return serialize_rental(rental, item)


@router.get("/my", response_model=list[RentalDetailResponse])
def my_rentals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的租借申请，使用 joinedload 一次性加载物品及所有者信息。"""
    rentals = (
        db.query(Rental)
        .options(joinedload(Rental.item).joinedload(Item.owner))
        .filter(Rental.borrower_id == current_user.id)
        .order_by(Rental.created_at.desc())
        .all()
    )

    # 一次性查询当前用户是否已评价这些租借，避免 N+1
    rental_ids = [r.id for r in rentals]
    reviewed_set = {
        row[0]
        for row in db.query(Review.rental_id)
        .filter(Review.rental_id.in_(rental_ids), Review.reviewer_id == current_user.id)
        .all()
    }

    result = []
    for rental in rentals:
        item = rental.item
        if item is None:
            continue

        has_reviewed = rental.id in reviewed_set
        result.append(serialize_rental(rental, item, has_reviewed))
    return result


@router.get("/requests", response_model=list[RentalRequestResponse])
def received_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户收到的所有租借申请（包含已处理），使用 joinedload 一次性加载物品和申请人信息。"""
    rentals = (
        db.query(Rental)
        .join(Item, Rental.item_id == Item.id)
        .options(joinedload(Rental.item).joinedload(Item.owner), joinedload(Rental.borrower))
        .filter(Item.owner_id == current_user.id)
        .order_by(Rental.created_at.desc())
        .all()
    )

    result = []
    for rental in rentals:
        item = rental.item
        borrower = rental.borrower
        if item is None or borrower is None:
            continue

        result.append(serialize_request(rental, item, borrower))

    return result


@router.put("/{rental_id}/approve", response_model=RentalDetailResponse)
def approve_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """同意租借申请。"""
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if rental is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="申请不存在")

    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == rental.item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该申请")

    if rental.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该申请已处理")

    rental.status = "active"
    item.status = "rented"

    db.add(rental)
    db.add(item)
    db.commit()
    db.refresh(rental)
    db.refresh(item)
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item.id).first()

    return serialize_rental(rental, item)


@router.put("/{rental_id}/reject", response_model=RentalDetailResponse)
def reject_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """拒绝租借申请。"""
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if rental is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="申请不存在")

    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == rental.item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该申请")

    if rental.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该申请已处理")

    rental.status = "rejected"

    db.add(rental)
    db.commit()
    db.refresh(rental)
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item.id).first()

    return serialize_rental(rental, item)


@router.put("/{rental_id}/return", response_model=RentalDetailResponse)
def return_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """归还租借物品。"""
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if rental is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="租借记录不存在")

    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == rental.item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if current_user.id != rental.borrower_id and current_user.id != item.owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权归还该物品")

    if rental.status != "active":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="只有租借中的物品可以归还")

    rental.status = "returned"
    item.status = "available"

    db.add(rental)
    db.add(item)
    db.commit()
    db.refresh(rental)
    db.refresh(item)
    item = db.query(Item).options(joinedload(Item.owner)).filter(Item.id == item.id).first()

    return serialize_rental(rental, item)