from datetime import datetime
from typing import Generic, List, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应。"""

    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class UserBase(BaseModel):
    student_id: str
    name: str
    phone: str


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    student_id: str
    password: str


class UserResponse(UserBase):
    id: int
    credit_score: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PublicUserResponse(BaseModel):
    """对外公开的用户信息，不包含手机号和学号等敏感字段。"""

    id: int
    name: str
    credit_score: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    student_id: Optional[str] = None


class ItemBase(BaseModel):
    name: str = Field(..., max_length=100)
    category: str = Field(..., max_length=50)
    type: Literal["rent", "secondhand"]
    description: Optional[str] = Field(None, max_length=1000)
    price: float = Field(..., ge=0)
    deposit: float = Field(..., ge=0)
    image_url: Optional[str] = Field(None, max_length=500)
    contact: str = Field(..., min_length=2, max_length=100)


class ItemCreate(ItemBase):
    pass


class ItemStatusUpdate(BaseModel):
    status: Optional[Literal["available", "sold"]] = None
    image_url: Optional[str] = Field(None, max_length=500)


class ItemResponse(ItemBase):
    id: int
    status: str
    owner_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ItemOwnerResponse(BaseModel):
    id: int
    name: str
    credit_score: int
    phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ItemOwnerPublicResponse(BaseModel):
    """公开可见的卖家信息，不包含手机号。"""

    id: int
    name: str
    credit_score: int

    model_config = ConfigDict(from_attributes=True)


class ItemOwnerPrivateResponse(BaseModel):
    """交易双方可见的卖家信息，包含手机号（仅所有者和租借者可见）。"""

    id: int
    name: str
    credit_score: int
    phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ItemResponsePublic(ItemBase):
    """公开物品详情，不含卖家手机号。"""

    id: int
    status: str
    owner_id: int
    created_at: datetime
    owner: ItemOwnerPublicResponse

    model_config = ConfigDict(from_attributes=True)


class ItemResponsePrivate(ItemBase):
    """私有物品详情，交易双方可见卖家手机号。"""

    id: int
    status: str
    owner_id: int
    created_at: datetime
    owner: ItemOwnerPrivateResponse

    model_config = ConfigDict(from_attributes=True)


class ItemWithOwnerResponse(ItemResponse):
    owner: ItemOwnerResponse


class RentalBase(BaseModel):
    item_id: int
    start_date: datetime
    end_date: datetime


class RentalCreate(RentalBase):
    pass


class RentalResponse(BaseModel):
    id: int
    item_id: int
    borrower_id: int
    start_date: datetime
    end_date: datetime
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RentalItemResponse(ItemResponse):
    owner: ItemOwnerResponse


class RentalBorrowerResponse(BaseModel):
    id: int
    name: str
    student_id: str
    credit_score: int

    model_config = ConfigDict(from_attributes=True)


class RentalDetailResponse(RentalResponse):
    item: RentalItemResponse
    has_reviewed: bool = False


class RentalRequestResponse(RentalDetailResponse):
    borrower: RentalBorrowerResponse


class ReviewCreate(BaseModel):
    rental_id: int
    reviewee_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)


class ReviewReviewerResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class ReviewResponse(BaseModel):
    id: int
    rental_id: int
    reviewer_id: int
    reviewee_id: int
    rating: int
    comment: Optional[str] = None
    created_at: datetime
    reviewer: ReviewReviewerResponse

    model_config = ConfigDict(from_attributes=True)


class ReviewListItemResponse(BaseModel):
    id: int
    reviewer_name: str
    rating: int
    comment: Optional[str] = None
    created_at: datetime