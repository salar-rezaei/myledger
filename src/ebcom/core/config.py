# src/ebcom/core/config.py
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import computed_field


class Settings(BaseSettings):
    app_env: str = os.getenv("APP_ENV")
    app_name: str = os.getenv("APP_NAME")
    app_debug: bool = os.getenv("APP_DEBUG")
    app_host: str = os.getenv("APP_HOST")
    app_port: int = os.getenv("APP_PORT")

    # Database
    postgres_db: str = os.getenv("POSTGRES_DB")
    postgres_user: str = os.getenv("POSTGRES_USER")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD")
    postgres_host: str = os.getenv("POSTGRES_HOST")
    postgres_port: int = os.getenv("POSTGRES_PORT")

    # Redis
    redis_host: str = os.getenv("REDIS_HOST")
    redis_port: int = os.getenv("REDIS_PORT")
    redis_db: int = os.getenv("REDIS_DB")
    idempotency_ttl_seconds: int = os.getenv("IDEMPOTENCY_TTL_SECONDS")

    # Auth
    secret_key: str = os.getenv("SECRET_KEY")
    access_token_expire_minutes: int = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_minutes: int = os.getenv("REFRESH_TOKEN_EXPIRE_MINUTES")

    # logging
    log_level: str = os.getenv("LOG_LEVEL")

    @computed_field
    @property
    def database_url(self) -> str:
        """Build database URL dynamically"""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field
    @property
    def redis_url(self) -> str:
        """Build Redis connection URL"""
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    model_config = SettingsConfigDict(
        env_file=".env" if os.getenv("APP_ENV") != "test" else ".env.test",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
