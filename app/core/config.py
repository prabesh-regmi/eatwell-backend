from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EatWell API"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"
    debug: bool = True

    database_url: str = "sqlite:///./eatwell.db"

    secret_key: str = Field(
        default="dev-only-change-me-use-openssl-rand-hex-32",
        min_length=32,
        description="HS256 signing key; RFC 7518 recommends at least 32 bytes",
    )
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    algorithm: str = "HS256"

    refresh_cookie_name: str = "eatwell_refresh"
    refresh_cookie_secure: bool = False
    refresh_cookie_samesite: str = "lax"
    refresh_cookie_path: str = "/api/v1/auth"

    cors_origins: str = "http://localhost:3000"

    frontend_url: str = "http://localhost:3000"
    resend_api_key: str = ""
    email_from: str = "EatWell <onboarding@resend.dev>"
    email_dry_run: bool = True

    uploads_dir: str = "./uploads"
    storage_backend: str = "local"
    max_upload_bytes: int = 10 * 1024 * 1024

    invitation_expire_days: int = 14
    password_reset_expire_hours: int = 2
    survey_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
