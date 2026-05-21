import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./echoshield.db"  # SQLite for dev; swap to asyncpg for prod
    )
    JWT_SECRET: str = os.getenv("JWT_SECRET", "echoshield-dev-secret-change-in-prod-xyz123")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24 * 30  # 30 days
    APP_ENV: str = os.getenv("APP_ENV", "development")
    CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001,https://echoshield.app").split(",")

    # ML Settings
     USE_MOCK_MODELS: bool = os.getenv("USE_MOCK_MODELS", "true").lower() == "true"
     MODEL_DEVICE: str = os.getenv("MODEL_DEVICE", "cpu")
     HF_TOKEN: Optional[str] = os.getenv("HF_TOKEN")

    class Config:
        env_file = ".env"


settings = Settings()
