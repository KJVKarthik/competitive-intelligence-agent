from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MarketIntel AI API"
    app_env: str = "development"
    frontend_url: str = "http://localhost:5173"
    api_prefix: str = "/api/v1"
    database_url: str = ""
    sqlite_path: str = "data/marketintel.db"
    data_mode: str = "demo"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    brave_api_key: str = ""
    permitted_feed_url: str = ""
    permitted_feed_token: str = ""
    app_access_token: str = ""
    app_serve_frontend: bool = False
    hindsight_api_key: str = ""
    hindsight_base_url: str = "https://api.hindsight.ai"
    hindsight_bank_id: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
