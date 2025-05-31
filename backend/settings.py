from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    llm_api_key: str
    base_url: str
    redis_url: str
    supabase_url: str
    supabase_anon_key: str
    supabase_role_key: str
    
    # GitHub OAuth settings (existing)
    git_client_id: str | None = None
    git_client_secret: str | None = None
    
    # GitHub App settings (for SSO)
    github_app_id: str | None = None
    github_app_name: str | None = None  # The app slug/name for installation URLs
    github_app_private_key_path: str | None = None
    github_app_installation_id: str | None = None
    github_webhook_secret: str | None = None

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore
