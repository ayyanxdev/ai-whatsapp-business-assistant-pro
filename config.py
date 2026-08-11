"""
Application Configuration Module.
Loads environment variables and sets system defaults.
"""

import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "AI WhatsApp Business Assistant Pro"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Database URL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./app.db")
    
    # Security & Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-jwt-key-for-local-dev-change-in-prod")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # WhatsApp Webhook Verification
    WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "my_secure_verify_token")
    WHATSAPP_API_TOKEN: str = os.getenv("WHATSAPP_API_TOKEN", "mock_whatsapp_token")

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()