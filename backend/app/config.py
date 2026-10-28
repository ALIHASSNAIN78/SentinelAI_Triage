from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://sentinel:sentinel_secure_pass@db:5432/sentinelai"
    redis_url: str = "redis://redis:6379/0"
    secret_key: str = "change-me"
    ingest_api_key: str = "wazuh-suricata-agent-key-demo"
    app_env: str = "development"
    session_idle_minutes: int = 30
    access_token_expire_minutes: int = 480
    cookie_secure: bool = False  # set True behind TLS in production
    cookie_samesite: str = "strict"
    rate_limit_ingest: str = "500/second"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
