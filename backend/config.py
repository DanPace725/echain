from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    PROJECT_NAME: str = "Civic Incident OS"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "CHANGE_THIS_IN_PRODUCTION" # TODO: generate a secure secret
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    
    # Database
    # Defaulting to SQLite for easy local setup without Docker.
    # To use Postgres: DATABASE_URL="postgresql://user:password@localhost:5432/echain"
    DATABASE_URL: str = "sqlite:///./echain.db"
    
    # Storage
    UPLOAD_DIR: Path = Path("evidence_vault")
    
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()

# Ensure upload directory exists
settings.UPLOAD_DIR.mkdir(exist_ok=True)
