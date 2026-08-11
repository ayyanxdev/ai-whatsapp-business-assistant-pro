from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ------------------------------------------------------------------------
    # APPLICATION
    # ------------------------------------------------------------------------

    APP_NAME: str = "AI WhatsApp Business Assistant"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # ------------------------------------------------------------------------
    # SERVER
    # ------------------------------------------------------------------------

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ------------------------------------------------------------------------
    # DATABASE
    # ------------------------------------------------------------------------

    DATABASE_URL: str = "sqlite:///./ai_assistant.db"

    # ------------------------------------------------------------------------
    # GROQ / AI
    # ------------------------------------------------------------------------

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ------------------------------------------------------------------------
    # WHATSAPP
    # ------------------------------------------------------------------------

    WHATSAPP_VERIFY_TOKEN: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = ""

    # ------------------------------------------------------------------------
    # AUTHENTICATION / JWT
    # ------------------------------------------------------------------------

    SECRET_KEY: str = "change-this-secret-key"

    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # ------------------------------------------------------------------------
    # FRONTEND
    # ------------------------------------------------------------------------

    FRONTEND_URL: str = "http://localhost:8000"

    # ------------------------------------------------------------------------
    # PYDANTIC SETTINGS
    # ------------------------------------------------------------------------

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# ============================================================================
# GLOBAL SETTINGS INSTANCE
# ============================================================================

settings = Settings()