
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    JWT_SECRET: str = "devsecretchangeme"
    JWT_ALG: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    DATABASE_URL: str = "sqlite:///./data.db"
    UPLOAD_DIR: str = "./data/uploads"

    class Config:
        env_file = ".env"

settings = Settings()
