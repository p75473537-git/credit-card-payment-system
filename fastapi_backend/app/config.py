from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "mysql://user:pass@localhost:3306/db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key")
    JWT_ALGORITHM: str = "HS256"
    PAYMENT_SUCCESS_RATE: float = 0.8
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:80"]

    class Config:
        env_file = ".env"


settings = Settings()