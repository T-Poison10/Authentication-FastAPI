import os
import secrets
from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext

SECRET_KEY = os.getenv("SECRET_KEY", "devsecret-change-me")
JWT_EXPIRE_MIN = int(os.getenv("JWT_EXPIRE_MIN", "30"))
ALGORITHM = "HS256"
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)

def create_jwt(email: str) -> str:
    payload = {"sub": email, "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MIN)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def create_one_time_token() -> str:
    return secrets.token_urlsafe(32)

def create_otp_code() -> str:
    # 6-digit numeric
    return f"{secrets.randbelow(10**6):06d}"

def magic_link_url(token: str) -> str:
    # Use your FastAPI server's URL, not file:// or :5500
    return f"http://127.0.0.1:8000/magic.html?token={token}"
def verify_link_url(token: str) -> str:
    return f"{APP_BASE_URL}/verify?token={token}"
