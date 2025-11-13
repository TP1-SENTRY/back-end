from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
import jwt
from app.core.config import Settings
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
from pathlib import Path

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = Settings()

# Initialize Firebase Admin SDK if a service account path is provided
_firebase_app_initialized = False
def _init_firebase():
    global _firebase_app_initialized
    if _firebase_app_initialized:
        return
    sa_path = settings.firebase_service_account
    if sa_path:
        p = Path(sa_path)
        if not p.exists():
            raise RuntimeError(f"Firebase service account file not found: {sa_path}")
        cred = credentials.Certificate(str(p))
        firebase_admin.initialize_app(cred)
        _firebase_app_initialized = True

# HTTP bearer scheme for extracting Authorization header
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode = {"sub": subject, "exp": expire}
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def verify_firebase_token(id_token: str) -> dict:
    """Verify a Firebase ID token and return the decoded token (claims).

    Raises HTTPException(401) if verification fails.
    """
    try:
        _init_firebase()
        decoded = firebase_auth.verify_id_token(id_token)
        return decoded
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase token: {e}")


def get_current_user_from_firebase(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    """FastAPI dependency to validate Authorization: Bearer <id_token> using Firebase.

    Returns decoded token (claims) on success.
    """
    token = credentials.credentials
    return verify_firebase_token(token)
