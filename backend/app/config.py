from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "f1-immersion-api"
    database_url: str = "postgresql+psycopg://f1:f1@localhost:5433/f1_immersion"
    cors_origins: list[str] = ["http://localhost:5173"]
    openf1_base_url: str = "https://api.openf1.org"
    openf1_timeout_seconds: float = 30.0


settings = Settings()
