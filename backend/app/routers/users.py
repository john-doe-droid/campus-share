import os
import re
import time
from collections import defaultdict
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import (
    _extract_token_from_request,
    blacklist_token,
    create_access_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.database import get_db
from app.models import User
from app.schemas import PublicUserResponse, Token, UserCreate, UserLogin, UserResponse

router = APIRouter(prefix="/api/users", tags=["users"])

# 内存登录限速器：IP -> 最近尝试时间戳列表（5 分钟内最多 5 次）
_login_attempts: defaultdict[str, List[float]] = defaultdict(list)


def _rate_limit_login(request: Request, max_attempts: int = 5, window: int = 300) -> None:
    """登录接口简易限速：单 IP 5 分钟内最多 5 次尝试。测试环境自动跳过。"""
    if os.getenv("CAMPUS_SHARE_TESTING"):
        return
    ip = request.client.host or "unknown"
    now = time.time()
    attempts = _login_attempts[ip]
    # 清理过期记录
    _login_attempts[ip] = [t for t in attempts if now - t < window]
    if len(_login_attempts[ip]) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录尝试过多，请5分钟后再试",
        )
    _login_attempts[ip].append(now)


@router.post("/register", response_model=UserResponse)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    """用户注册接口。"""
    if not re.fullmatch(r"^\d{13}$", user_in.student_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="学号必须为13位数字")

    if not re.fullmatch(r"^1[3-9]\d{9}$", user_in.phone):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="手机号格式不正确")

    if not re.fullmatch(
        r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*])[A-Za-z\d!@#$%^&*]{8,}$",
        user_in.password,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码强度不足，需至少8位且包含大小写字母、数字和特殊符号",
        )

    if db.query(User).filter(User.student_id == user_in.student_id).first() is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该学号已注册")

    if db.query(User).filter(User.phone == user_in.phone).first() is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已注册")

    hashed_password = get_password_hash(user_in.password)
    new_user = User(
        student_id=user_in.student_id,
        name=user_in.name,
        phone=user_in.phone,
        hashed_password=hashed_password,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该学号或手机号已被使用")

    return new_user


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息。"""
    return current_user


@router.post("/login", response_model=Token)
def login_user(
    user_in: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _rate_check: None = Depends(_rate_limit_login),
):
    """用户登录接口（带限速），登录成功后设置 HttpOnly Cookie。"""
    user = db.query(User).filter(User.student_id == user_in.student_id).first()
    if user is None or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="学号或密码错误")

    access_token = create_access_token(data={"sub": user.student_id})

    # 生产环境开启 secure，本地开发保持 False 以便 http://localhost 调试
    secure_cookie = os.getenv("ENV", "dev").lower() == "production"
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )

    return Token(access_token=access_token, token_type="bearer")


@router.get("/{user_id}", response_model=PublicUserResponse)
def read_public_user(user_id: int, db: Session = Depends(get_db)):
    """获取指定用户的公开信息（用户主页）。"""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """登出：将当前 token 加入数据库黑名单并清除 Cookie。"""
    token = _extract_token_from_request(request)
    if token:
        blacklist_token(db, token)

    response.delete_cookie(key="access_token", path="/")
    return {"detail": "已退出登录"}


