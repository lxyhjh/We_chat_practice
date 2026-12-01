from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    tavily_api_key: str = ""
    enable_web_search: bool = True
    dashscope_api_key: str = ""
    cos_secret_id: str = ""
    cos_secret_key: str = ""
    cos_bucket: str = ""
    cos_region: str = ""
    cos_domain: str = ""
    wechat_app_id: str = ""
    wechat_app_secret: str = ""
    database_url: str = ""
    jwt_secret: str = ""
    jwt_issuer: str = "chuangguan-fuxian"
    access_token_minutes: int = 30
    refresh_token_days: int = 30
    completion_ticket_secret: str = ""
    completion_ticket_hours: int = 24
    test_login_enabled: bool = False

    model_config = {
        "env_file": str(Path(__file__).resolve().parents[2] / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()
