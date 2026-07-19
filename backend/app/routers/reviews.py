from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import Item, Rental, Review, User
from app.schemas import ReviewCreate, ReviewListItemResponse, ReviewResponse

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


def update_credit_score(reviewee: User, rating: int) -> None:
    """根据评分更新被评价者信用分。"""
    if rating >= 4:
        reviewee.credit_score += 2
    elif rating == 3:
        reviewee.credit_score += 0
    else:
        reviewee.credit_score -= 5

    if reviewee.credit_score < 0:
        reviewee.credit_score = 0


@router.post("/", response_model=ReviewResponse)
def create_review(
    review_in: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建评价。"""
    if review_in.rating < 1 or review_in.rating > 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评分必须在 1 到 5 之间")

    rental = db.query(Rental).filter(Rental.id == review_in.rental_id).first()
    if rental is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="租借记录不存在")

    item = db.query(Item).filter(Item.id == rental.item_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")

    if current_user.id != rental.borrower_id and current_user.id != item.owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="只有租借参与者才能评价")

    if rental.status != "returned":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="只有已归还的租借才能评价")

    if review_in.reviewee_id != rental.borrower_id and review_in.reviewee_id != item.owner_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="被评价者必须是租借的另一方")

    if review_in.reviewee_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能评价自己")

    existing_review = (
        db.query(Review)
        .filter(
            Review.rental_id == review_in.rental_id,
            Review.reviewer_id == current_user.id,
            Review.reviewee_id == review_in.reviewee_id,
        )
        .first()
    )
    if existing_review is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="您已经评价过该用户")

    reviewee = db.query(User).filter(User.id == review_in.reviewee_id).first()
    if reviewee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="被评价者不存在")

    review = Review(
        rental_id=rental.id,
        reviewer_id=current_user.id,
        reviewee_id=reviewee.id,
        rating=review_in.rating,
        comment=review_in.comment,
    )

    update_credit_score(reviewee, review_in.rating)

    db.add(review)
    db.add(reviewee)
    db.commit()
    db.refresh(review)

    return {
        "id": review.id,
        "rental_id": review.rental_id,
        "reviewer_id": review.reviewer_id,
        "reviewee_id": review.reviewee_id,
        "rating": review.rating,
        "comment": review.comment,
        "created_at": review.created_at,
        "reviewer": {
            "id": current_user.id,
            "name": current_user.name,
        },
    }


@router.get("/user/{user_id}", response_model=list[ReviewListItemResponse])
def get_user_reviews(user_id: int, db: Session = Depends(get_db)):
    """查看某用户收到的所有评价，使用 joinedload 一次性加载评价者信息。"""
    reviews = (
        db.query(Review)
        .options(joinedload(Review.reviewer))
        .filter(Review.reviewee_id == user_id)
        .order_by(Review.created_at.desc())
        .all()
    )

    result = []
    for review in reviews:
        reviewer = review.reviewer
        reviewer_name = reviewer.name if reviewer else "未知用户"
        result.append(
            {
                "id": review.id,
                "reviewer_name": reviewer_name,
                "rating": review.rating,
                "comment": review.comment,
                "created_at": review.created_at,
            }
        )

    return result