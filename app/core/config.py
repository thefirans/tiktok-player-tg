from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    telegram_bot_token: str | None = Field(
        default=None,
        validation_alias="TELEGRAM_BOT_TOKEN",
    )
    storage_dir: Path = Field(default=Path("storage/tmp"), validation_alias="STORAGE_DIR")
    max_video_size_mb: int = Field(default=45, validation_alias="MAX_VIDEO_SIZE_MB")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    api_host: str = Field(default="0.0.0.0", validation_alias="API_HOST")
    api_port: int = Field(default=8000, validation_alias="API_PORT")
    ytdlp_cookies_from_browser: str | None = Field(
        default=None,
        validation_alias="YTDLP_COOKIES_FROM_BROWSER",
    )
    ytdlp_cookie_file: str | None = Field(
        default=None,
        validation_alias="YTDLP_COOKIE_FILE",
    )
    ytdlp_impersonate: str | None = Field(
        default=None,
        validation_alias="YTDLP_IMPERSONATE",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_video_size_bytes(self) -> int:
        return self.max_video_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
