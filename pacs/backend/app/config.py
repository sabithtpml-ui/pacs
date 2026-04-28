import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://pacs_user:changeme@postgres/pacs_db")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    ORTHANC_URL: str = os.getenv("ORTHANC_URL", "http://orthanc:8042")
    ORTHANC_USERNAME: str = os.getenv("ORTHANC_USERNAME", "orthanc")
    ORTHANC_PASSWORD: str = os.getenv("ORTHANC_PASSWORD", "orthanc")
    AUTHENTIK_INTERNAL_URL: str = os.getenv("AUTHENTIK_INTERNAL_URL", "http://authentik-server:9000")
    AUTHENTIK_PUBLIC_URL: str = os.getenv("AUTHENTIK_PUBLIC_URL", "http://localhost:9000")
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "minio:9000")
    MINIO_USER: str = os.getenv("MINIO_USER", "minioadmin")
    MINIO_PASSWORD: str = os.getenv("MINIO_PASSWORD", "changeme")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "changeme_another_long_string")

settings = Settings()
