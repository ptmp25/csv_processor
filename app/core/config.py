from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./test.db"
    UPLOADS_DIR: str = "uploads"
    PROCESSED_DIR: str = "processed"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024
    SECRET_KEY: str = "secret"
    ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
