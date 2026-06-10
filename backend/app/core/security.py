import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.core.exceptions import UnauthorizedException, ForbiddenException

security_scheme = HTTPBearer(auto_error=False)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), 
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=settings.JWT_EXPIRATION_HOURS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise UnauthorizedException("Token 无效或已过期")


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedException("请先登录")
    payload = decode_access_token(credentials.credentials)
    username = payload.get("sub")
    if username is None:
        raise UnauthorizedException("Token 无效")
    result = await db.execute(select(User).where(User.username == username, User.is_active == 1))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedException("用户不存在或已被禁用")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise ForbiddenException("需要管理员权限")
    return current_user


async def get_user_from_token(
    token: str,
    db: AsyncSession,
) -> User:
    """从 token 字符串解析用户"""
    payload = decode_access_token(token)
    username = payload.get("sub")
    if username is None:
        raise UnauthorizedException("Token 无效")
    result = await db.execute(select(User).where(User.username == username, User.is_active == 1))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedException("用户不存在或已被禁用")
    return user


async def get_current_user_for_download(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    token: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """下载接口专用认证：优先用 Authorization header，其次用 ?token= 查询参数"""
    if credentials:
        return await get_user_from_token(credentials.credentials, db)
    if token:
        return await get_user_from_token(token, db)
    raise UnauthorizedException("请先登录")


async def require_admin_for_download(
    current_user: User = Depends(get_current_user_for_download),
) -> User:
    if current_user.role != "admin":
        raise ForbiddenException("需要管理员权限")
    return current_user
