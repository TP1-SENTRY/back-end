from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
import jwt
import time
import json
import urllib.request
from app.core.config import Settings
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
from pathlib import Path

# JWKS endpoint (JSON Web Key Set) for verifying Firebase ID tokens (works with PyJWKClient)
_FIREBASE_JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
# Fallback X.509 certs endpoint (PEM format)
_FIREBASE_CERTS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
# cache for certs: {'certs': {kid: cert_pem}, 'ts': timestamp}
_certs_cache: dict = {}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = Settings()

# Initialize Firebase Admin SDK if a service account path is provided
_firebase_app_initialized = False
def _init_firebase():
    """Initialize Firebase Admin SDK if a service account path is provided.

    If no service account path is configured, do not raise — verification will
    fall back to public-key verification using Google's certs.
    """
    global _firebase_app_initialized
    if _firebase_app_initialized:
        return
    sa_path = settings.firebase_service_account
    if sa_path and Path(sa_path).exists():
        cred = credentials.Certificate(str(Path(sa_path)))
        firebase_admin.initialize_app(cred)
        _firebase_app_initialized = True
    else:
        # Initializing only with project_id is allowed for token verification
        print(f"Warning: Firebase service account missing. Initializing with project_id={settings.firebase_project_id} for token verification.")
        try:
            firebase_admin.initialize_app(options={'projectId': settings.firebase_project_id})
            _firebase_app_initialized = True
        except ValueError:
            pass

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
    # Try Admin SDK verification if initialized or configured
    try:
        try:
            _init_firebase()
        except RuntimeError:
            # service account missing — we'll fallback below
            pass

        if _firebase_app_initialized:
            decoded = firebase_auth.verify_id_token(id_token)
            return decoded
    except Exception:
        # If admin verification fails for any reason, proceed to manual verification
        pass

    # Manual verification using Google's public keys (no service account required)
    try:
        return _verify_firebase_token_with_public_keys(id_token)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase token: {e}")


def _fetch_firebase_certs() -> dict:
    """Fetch and cache the Firebase public certs JSON.

    Returns a dict mapping kid -> PEM certificate string.
    """
    global _certs_cache
    now = time.time()
    # cache for 1 hour
    if _certs_cache and (now - _certs_cache.get('ts', 0) < 3600):
        return _certs_cache.get('certs', {})

    with urllib.request.urlopen(_FIREBASE_CERTS_URL, timeout=10) as resp:
        body = resp.read()
        certs = json.loads(body.decode('utf-8'))
        _certs_cache = {'certs': certs, 'ts': now}
        return certs


def _verify_firebase_token_with_public_keys(id_token: str) -> dict:
    """Verify Firebase ID token signature and claims using Google's public keys.

    This function does not require the Firebase Admin SDK service account.
    """
    # Prefer using PyJWKClient (handles JWK -> key parsing reliably)
    try:
        try:
            # Use JWKS endpoint with PyJWKClient which returns JWKs suitable for PyJWT
            jwk_client = jwt.PyJWKClient(_FIREBASE_JWKS_URL)
            signing_key = jwk_client.get_signing_key_from_jwt(id_token).key
            decoded = jwt.decode(
                id_token,
                signing_key,
                algorithms=['RS256'],
                audience=settings.firebase_project_id if settings.firebase_project_id else None,
                issuer=f"https://securetoken.google.com/{settings.firebase_project_id}" if settings.firebase_project_id else None,
            )
            return decoded
        except Exception:
            # Fall back to manual cert retrieval if PyJWKClient fails
            pass

        # Manual fallback (older method): decode header, fetch cert and verify
        unverified_header = jwt.get_unverified_header(id_token)
        kid = unverified_header.get('kid')
        if not kid:
            raise HTTPException(status_code=401, detail="Invalid Firebase token: missing kid in header")

        certs = _fetch_firebase_certs()
        cert = certs.get(kid)
        if not cert:
            raise HTTPException(status_code=401, detail="Invalid Firebase token: matching cert not found")

        decoded = jwt.decode(
            id_token,
            cert,
            algorithms=['RS256'],
            audience=settings.firebase_project_id if settings.firebase_project_id else None,
            issuer=f"https://securetoken.google.com/{settings.firebase_project_id}" if settings.firebase_project_id else None,
        )
        return decoded
    except jwt.ExpiredSignatureError as e:
        raise HTTPException(status_code=401, detail=f"Firebase token expired: {e}")
    except jwt.InvalidAudienceError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase token audience: {e}")
    except jwt.InvalidIssuerError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase token issuer: {e}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Firebase token verification failed: {e}")


def get_current_user_from_firebase(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    """FastAPI dependency to validate Authorization: Bearer <id_token> using Firebase.

    Returns decoded token (claims) on success.
    """
    token = credentials.credentials
    return verify_firebase_token(token)
