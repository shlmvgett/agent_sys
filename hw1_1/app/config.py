from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://secrets:secrets@localhost:5432/secrets_scan"
    persist_scans: bool = True


settings = Settings()
