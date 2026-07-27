from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from typing import Optional
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import TokenBlacklist, User
from app.schemas import TokenData

# 兼容 .env 与 .env.local，优先读取 .env
env_path = Path(__file__).resolve().parent.parent / ".env"
if not env_path.exists():
    env_path = Path(__file__).resolve().parent.parent / ".env.local"
load_dotenv(dotenv_path=env_path)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY not set in environment")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/users/login")


def _extract_token_from_request(request: Request, token: Optional[str] = None) -> Optional[str]:
    """提取认证 token：显式 Authorization header 优先，其次 Cookie。"""
    # FastAPI OAuth2 依赖已解析的 token
    if token:
        return token
    # 兼容旧客户端或测试直接传 Header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header[7:]
    # 前端正常通过 HttpOnly Cookie 发送
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        return cookie_token
    return None


def _decode_token(token: str) -> Optional[dict]:
    """解码 JWT，失败返回 None。"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def _is_token_blacklisted(db: Session, jti: str) -> bool:
    """查询数据库判断 token jti 是否在黑名单中。"""
    return (
        db.query(TokenBlacklist)
        .filter(TokenBlacklist.token_jti == jti)
        .first()
        is not None
    )


def _cleanup_expired_blacklist(db: Session) -> None:
    """清理已过期的黑名单记录。"""
    now = datetime.now(timezone.utc)
    db.query(TokenBlacklist).filter(TokenBlacklist.expires_at < now).delete()
    db.commit()


def blacklist_token(db: Session, token: str) -> None:
    """将 token 加入数据库黑名单，使其立即失效。"""
    payload = _decode_token(token)
    if payload is None:
        return

    jti = payload.get("jti")
    exp = payload.get("exp")
    if jti is None or exp is None:
        return

    expiry = datetime.fromtimestamp(exp, tz=timezone.utc)
    db.add(TokenBlacklist(token_jti=jti, expires_at=expiry))
    db.commit()
    _cleanup_expired_blacklist(db)


def is_token_blacklisted(db: Session, token: str) -> bool:
    """判断 token 是否已在黑名单中，同时清理过期记录。"""
    payload = _decode_token(token)
    if payload is None:
        return True

    jti = payload.get("jti")
    if jti is None:
        return True

    blacklisted = _is_token_blacklisted(db, jti)
    _cleanup_expired_blacklist(db)
    return blacklisted


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    if not data.get("sub"):
        raise ValueError("sub required")
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({
        "exp": expire,
        "jti": str(uuid4()),
    })
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _get_user_from_token(db: Session, token: str) -> Optional[User]:
    """从 token 中解析用户，token 无效或黑名单中返回 None。"""
    payload = _decode_token(token)
    if payload is None:
        return None

    jti = payload.get("jti")
    student_id: Optional[str] = payload.get("sub")
    if jti is None or student_id is None:
        return None

    if _is_token_blacklisted(db, jti):
        return None

    return db.query(User).filter(User.student_id == student_id).first()


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> User:
    """获取当前登录用户，优先从 Cookie 读取 token，其次从 Header 读取。"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    actual_token = _extract_token_from_request(request, token)
    if actual_token is None:
        raise credentials_exception

    user = _get_user_from_token(db, actual_token)
    if user is None:
        raise credentials_exception

    _cleanup_expired_blacklist(db)
    return user
