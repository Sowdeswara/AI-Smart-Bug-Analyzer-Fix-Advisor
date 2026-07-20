"""
config.py

Centralized application configuration for the AI Smart Bug Analyzer backend.

All configurable values (paths, limits, allowed file types) are defined here
and can be overridden using environment variables or a `.env` file. This
keeps configuration out of business logic and makes the app easy to deploy
in different environments (local, CI, cloud) without code changes.
"""

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Values can be overridden by defining them in a `.env` file at the
    backend root, or as real OS environment variables (OS env takes
    precedence over `.env`).
    """

    # --- General app metadata ---
    APP_NAME: str = "AI Smart Bug Analyzer & Fix Advisor"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    # --- CORS ---
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # --- File upload settings ---
    UPLOAD_DIR: Path = Path(__file__).resolve().parent / "uploads"
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_FILE_EXTENSIONS: List[str] = [".pdf", ".docx", ".txt", ".log"]
    MAX_FILES_PER_SUBMISSION: int = 5

    # --- Logging ---
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_file_size_bytes(self) -> int:
        """Convenience property to get max file size in bytes."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


# Singleton settings instance used across the application.
settings = Settings()

# Ensure the upload directory exists at startup.
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
