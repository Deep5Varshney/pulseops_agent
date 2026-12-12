from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str = ""
    openai_api_key: str = ""
    model_name: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    mcp_server_url: str = "http://127.0.0.1:8001/mcp"
    database_url: str = "sqlite:///./pulseops_local.db"
    max_agent_steps: int = 6
    cors_origins: str = "http://localhost:3000"


settings = Settings()