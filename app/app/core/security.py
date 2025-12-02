from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import get_settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password[:72])


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_token(data: Dict[str, Any], expires_delta: timedelta, refresh: bool = False) -> str:
    settings = get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire})
    if refresh:
        secret_key = settings.jwt_refresh_secret_key
    else:
        secret_key = settings.jwt_secret_key
    return jwt.encode(to_encode, secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, refresh: bool = False) -> Dict[str, Any]:
    settings = get_settings()
    secret_key = settings.jwt_refresh_secret_key if refresh else settings.jwt_secret_key
    try:
        payload = jwt.decode(token, secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise ValueError("invalid token")
    return payload


