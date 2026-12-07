"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "InterviewGenius AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # AI Configuration
    AI_MODE: str = "openai"  # "openai" or "mock"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_TTS_MODEL: str = "tts-1"
    OPENAI_STT_MODEL: str = "whisper-1"

    # Security & JWT
    SECRET_KEY: str = "dev-secret-key-change-in-production-interviewgenius-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database & Redis
    DATABASE_URL: str = "sqlite:///./interviewgenius.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Uploads
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = "./uploads"

    # Code Execution Sandbox
    CODE_EXECUTION_TIMEOUT_SECONDS: int = 5
    CODE_EXECUTION_MAX_MEMORY_MB: int = 128

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def effective_ai_mode(self) -> str:
        """Use OpenAI only when AI_MODE is 'openai' and a non-placeholder key is provided."""
        if (
            self.AI_MODE.lower() == "openai"
            and self.OPENAI_API_KEY
            and self.OPENAI_API_KEY != "your_openai_api_key_here"
        ):
            return "openai"
        return "mock"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
