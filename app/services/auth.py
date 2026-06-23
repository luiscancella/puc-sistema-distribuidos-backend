from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from ..config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _parse_expires_in(expires_in: str) -> timedelta:
    if expires_in.endswith("d"):
        return timedelta(days=int(expires_in[:-1]))
    if expires_in.endswith("h"):
        return timedelta(hours=int(expires_in[:-1]))
    return timedelta(minutes=int(expires_in))


def create_token(student_id: str, email: str) -> str:
    expire = datetime.now(timezone.utc) + _parse_expires_in(settings.JWT_EXPIRES_IN)
    payload = {"studentId": student_id, "email": email, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        return None
