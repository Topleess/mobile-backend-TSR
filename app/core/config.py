import os
from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    # ВАЖНО: Тут должно быть имя сервиса из docker-compose (обычно db или hemoday_db)
    POSTGRES_HOST: str = "db" 
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "hemoday"
    POSTGRES_USER: str = "hemoday"
    POSTGRES_PASSWORD: str = "password"

    # Mail settings removed as requested
    
    # JWT
    SECRET_KEY: str = "your-secret-key-change-this"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    
    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10485760  # 10MB
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"
    
    @property
    def database_url(self) -> str:
        """Construct database URL"""
        return (
            f"postgres://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

settings = Settings()

# Ensure upload directory exists
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# Tortoise-ORM configuration for Aerich
TORTOISE_ORM = {
    "connections": {
        "default": settings.database_url
    },
    "apps": {
        "models": {
            "models": [
                "app.models.user",
                "app.models.family",
                "app.models.tsr_item",     # New model
                "app.models.reminder",     
                "app.models.sos_request",  # Added SOS Request model
                # "app.models.document",     # Keeping if generic
                "aerich.models",           
                # "app.models.password_reset", # Removed
                ],
            "default_connection": "default",
        },
    },
}