import os
from functools import lru_cache


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./eduadapt.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    ALLOWED_EXTENSIONS: tuple = (".pdf", ".docx")
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1200"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

    GRANITE_API_URL: str = os.getenv(
        "GRANITE_API_URL", "https://us-south.ml.cloud.ibm.com/ml/v1/text/generation?version=2023-05-29"
    )
    GRANITE_API_KEY: str = os.getenv("GRANITE_API_KEY", "")
    GRANITE_PROJECT_ID: str = os.getenv("GRANITE_PROJECT_ID", "")
    GRANITE_MODEL_ID: str = os.getenv("GRANITE_MODEL_ID", "ibm/granite-3-8b-instruct")
    GRANITE_IAM_URL: str = "https://iam.cloud.ibm.com/identity/token"
    GRANITE_MOCK: bool = os.getenv("GRANITE_MOCK", "").lower() in ("1", "true") or not os.getenv("GRANITE_API_KEY")

    DUPLICATE_THRESHOLD: float = float(os.getenv("DUPLICATE_THRESHOLD", "0.85"))
    WEAK_TOPIC_THRESHOLD: float = 60.0
    STRONG_TOPIC_THRESHOLD: float = 80.0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
