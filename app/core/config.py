from pydantic_settings import BaseSettings
from typing import Literal

class Settings(BaseSettings):
    env: str = "development"
    debug: bool = True
    database_url: str = "sqlite:///./sentry.db"
    secret_key: str = "CHANGE_ME"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # Optional path to Firebase service account JSON for verifying ID tokens
    firebase_service_account: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# instantiate default settings
Settings = Settings
