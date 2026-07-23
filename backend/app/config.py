"""
Central place for all environment-driven configuration.
Everything here is read once at import time via pydantic-settings.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    groq_api_key: str = ""
    groq_model: str = "gemma2-9b-it"
    groq_chat_model: str = "llama-3.3-70b-versatile"
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/aivoa_complaints"
    cors_origins: str = "http://localhost:5173"

    class Config:
        env_file = ".env"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
