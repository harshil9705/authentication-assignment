from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    email_verification_expire_hours: int = 24
    password_reset_expire_minutes: int = 30

    frontend_url: str = "http://localhost:3000"

    login_max_failed_per_email: int = 5
    login_max_failed_per_ip: int = 20
    login_attempt_window_minutes: int = 15
    trust_forwarded_for: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
