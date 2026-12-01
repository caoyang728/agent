from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AtomLite"
    database_url: str = "postgresql+asyncpg://atoms:atoms@localhost:5432/atoms"

    # LLM：OpenAI 兼容协议，默认指向 DeepSeek
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_timeout_seconds: int = 180
    # 推理型模型（如 deepseek-flash）的推理内容同样消耗 token 预算，需要留足空间
    llm_max_tokens: int = 8192
    mock_llm: bool = False

    max_concurrent_generations: int = 3
    max_versions_per_project: int = 50
    max_html_bytes: int = 512 * 1024
    daily_generation_quota: int = 200

    seed_examples: bool = True
    cors_origins: str = "*"

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        return value

    @property
    def use_mock_llm(self) -> bool:
        return self.mock_llm or not self.llm_api_key.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
