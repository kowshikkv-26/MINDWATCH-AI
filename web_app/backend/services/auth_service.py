from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import os
import threading
import time
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from config import settings
from database import get_db
from models.models import User
from schemas.auth import TokenData

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

_USER_CACHE_TTL = 60.0
_USER_CACHE: dict[str, tuple[float, "CachedUser"]] = {}
_USER_CACHE_LOCK = threading.Lock()


@dataclass(frozen=True)
class CachedUserSettings:
    include_ai_in_analytics: bool = False
    monitoring_enabled: bool = True
    notifications_enabled: bool = False


@dataclass(frozen=True)
class CachedUser:
    id: int
    name: str
    email: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    settings: Optional[CachedUserSettings]


def _snapshot_user(user: User) -> CachedUser:
    s = user.settings
    cached_settings = (
        CachedUserSettings(
            include_ai_in_analytics=bool(getattr(s, "include_ai_in_analytics", False)),
            monitoring_enabled=bool(getattr(s, "monitoring_enabled", True)),
            notifications_enabled=bool(getattr(s, "notifications_enabled", False)),
        )
        if s is not None
        else None
    )
    return CachedUser(
        id=user.id,
        name=user.name or "",
        email=user.email,
        created_at=user.created_at,
        updated_at=user.updated_at,
        settings=cached_settings,
    )


def warm_user_cache(user: User) -> None:
    """Populate auth user cache immediately on login or registration."""
    if "PYTEST_CURRENT_TEST" in os.environ or user is None:
        return
    normalized = (user.email or "").strip().lower()
    if not normalized:
        return
    snap = _snapshot_user(user)
    with _USER_CACHE_LOCK:
        if len(_USER_CACHE) > 2000:
            _USER_CACHE.clear()
        _USER_CACHE[normalized] = (time.monotonic(), snap)


def invalidate_user_cache(email: Optional[str] = None, user_id: Optional[int] = None) -> None:
    """Drop cached auth user identity on registration or settings changes."""
    with _USER_CACHE_LOCK:
        if email is None and user_id is None:
            _USER_CACHE.clear()
            return
        if email:
            _USER_CACHE.pop(email.strip().lower(), None)
        if user_id is not None:
            keys = [k for k, (_, u) in _USER_CACHE.items() if u.id == user_id]
            for k in keys:
                _USER_CACHE.pop(k, None)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def get_user_by_email(db: Session, email: str):
    normalized_email = email.strip().lower()
    # Exact match uses the unique B-tree index on users.email; fallback handles legacy mixed-case rows.
    user = (
        db.query(User)
        .options(joinedload(User.settings))
        .filter(User.email == normalized_email)
        .first()
    )
    if user is None:
        user = (
            db.query(User)
            .options(joinedload(User.settings))
            .filter(func.lower(User.email) == normalized_email)
            .first()
        )
    return user


def _resolve_cached_user(db: Session, email: str):
    normalized = email.strip().lower()
    use_cache = "PYTEST_CURRENT_TEST" not in os.environ
    if use_cache:
        now_m = time.monotonic()
        with _USER_CACHE_LOCK:
            entry = _USER_CACHE.get(normalized)
            if entry is not None and (now_m - entry[0]) < _USER_CACHE_TTL:
                return entry[1]

    user = get_user_by_email(db, email=normalized)
    if user is None:
        return None
    if use_cache:
        snap = _snapshot_user(user)
        with _USER_CACHE_LOCK:
            if len(_USER_CACHE) > 2000:
                _USER_CACHE.clear()
            _USER_CACHE[normalized] = (time.monotonic(), snap)
        return snap
    return user

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not isinstance(email, str) or not email:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception
    user = _resolve_cached_user(db, email=token_data.email)
    if user is None:
        raise credentials_exception
    return user


oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="api/auth/login", auto_error=False)


async def get_optional_current_user(token: Optional[str] = Depends(oauth2_scheme_optional), db: Session = Depends(get_db)) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not isinstance(email, str) or not email:
            return None
        return _resolve_cached_user(db, email=email)
    except JWTError:
        return None
