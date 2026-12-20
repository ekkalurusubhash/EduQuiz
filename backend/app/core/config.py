from functools import lru_cache
from secrets import token_urlsafe

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Classroom Quiz"
    secret_key: str = Field(default_factory=lambda: token_urlsafe(48), min_length=32)
    admin_password: str = Field(default="Admin123!", min_length=8)
    database_url: str = "sqlite:///./edu_quiz.db"
    access_token_expire_minutes: int = Field(default=60, gt=0)
    quiz_session_ttl_minutes: int = Field(default=60, gt=0)
    frontend_origins: str = "http://localhost:4200"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("secret_key")
    @classmethod
    def reject_example_secret(cls, value: str) -> str:
        if value == "replace-this-with-a-long-random-secret":
            raise ValueError("Set SECRET_KEY to a unique random value before starting the API.")
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
