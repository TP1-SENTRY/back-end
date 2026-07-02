from pydantic_settings import BaseSettings
from typing import Literal

class Settings(BaseSettings):
    env: str = "development"
    debug: bool = True
    # For production (Cloud Run / AWS ECS): set DATABASE_URL env var with PostgreSQL connection string
    # For local dev: uses SQLite by default
    database_url: str = "sqlite:///./sentry.db"
    secret_key: str = "CHANGE_ME"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # Optional path to Firebase service account JSON for verifying ID tokens
    firebase_service_account: str | None = None
    # Optional Firebase project id used to validate ID token audience/issuer when
    # not using a service account. Set this to your Firebase project id.
    firebase_project_id: str | None = None

    # --- AWS / S3 (uploads + model storage) ---
    # AWS region used by boto3 clients (S3, etc.). Defaults to the env var or sa-east-1.
    aws_region: str = "sa-east-1"
    # If set, uploads are stored in this S3 bucket instead of the local ./uploads dir.
    s3_bucket: str | None = None
    # Optional public base URL for served objects (e.g. CloudFront domain). If unset,
    # the standard S3 virtual-hosted URL is used.
    s3_public_base_url: str | None = None
    # Optional URL to download the YOLO model on startup (HTTPS or s3://bucket/key).
    model_url: str | None = None

    # --- CORS ---
    # Comma-separated list of allowed origins. Use "*" only for local dev.
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        raw = (self.cors_origins or "").strip()
        if raw == "*" or raw == "":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def use_s3(self) -> bool:
        return bool(self.s3_bucket)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# instantiate default settings
Settings = Settings
