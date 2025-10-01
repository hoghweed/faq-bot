"""
Application configuration using Pydantic Settings.
"""

from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache
import unicodedata


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # Application Settings
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # CORS Settings
    CORS_ORIGINS: list[str] = ["http://localhost:8501", "http://localhost:3000"]
    
    # FAQ Matching Configuration
    SIMILARITY_THRESHOLD_HIGH: float = 0.85
    SIMILARITY_THRESHOLD_MEDIUM: float = 0.70
    MAX_FAQ_RESULTS: int = 3
    
    # Caching
    ENABLE_CACHE: bool = True
    CACHE_TTL: int = 3600
    
    # Database Configuration
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "faq_user"
    POSTGRES_PASSWORD: str = "faq_password"
    POSTGRES_DB: str = "faq_assistant"
    
    @property
    def database_url(self) -> str:
        """Construct sync database URL."""
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    @property
    def async_database_url(self) -> str:
        """Construct async database URL for LangChain."""
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    @field_validator('OPENAI_API_KEY', mode='before')
    @classmethod
    def clean_api_key(cls, v):
        """Clean API key to ensure it's ASCII-safe."""
        if not v:
            return v
        v = str(v).strip()
        v = unicodedata.normalize('NFKD', v)
        v = v.encode('ascii', 'ignore').decode('ascii')
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()