"""Application configuration loaded from .env file."""

from pydantic_settings import BaseSettings
from functools import lru_cache
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    # PostgreSQL
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "hotwheels"
    db_user: str = "postgres"
    db_password: str = ""

    # Connection pool, per app process (keep small when running many instances)
    db_pool_size: int = 3
    db_max_overflow: int = 2

    # Azure Blob Storage
    azure_storage_connection_string: str = ""
    azure_storage_container_name: str = "hotwheels-images"
    # Serve images through the app, for storage the browser cannot reach
    image_proxy: bool = False

    # App
    instance_name: str = ""  # shown in the UI; defaults to the hostname
    secret_key: str = "change-me-in-production"
    database_url: str | None = None  # optional full override

    @property
    def db_url(self) -> str | URL:
        if self.database_url:
            return self.database_url
        return URL.create(
            "postgresql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
