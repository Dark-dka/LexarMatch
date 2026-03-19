from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    BOT_TOKEN: str
    DATABASE_URL: str
    REDIS_URL: str
    ADMIN_IDS: List[int] = []
    REPORT_THRESHOLD: int = 5
    DAILY_LIKE_LIMIT: int = 50

    @classmethod
    def _parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(i.strip()) for i in v.split(",") if i.strip()]
        return v


settings = Settings()
