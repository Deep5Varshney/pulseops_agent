from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    model_name: str = "gpt-4o-mini"
    database_url: str = "sqlite:///./pulseops_local.db"
    max_agent_steps: int = 6
    cors_origins: str = "http://localhost:3000"


settings = Settings()