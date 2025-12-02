from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Mini CRM"
    debug: bool = False

    database_url: str = Field(
        "postgresql+psycopg2://postgres:postgres@localhost:5432/mini_crm",
        env="DATABASE_URL",
    )

    jwt_secret_key: str = Field("secret", env="JWT_SECRET_KEY")
    jwt_refresh_secret_key: str = Field("refresh-secret", env="JWT_REFRESH_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()


