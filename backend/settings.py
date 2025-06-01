from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    base_url: str

    supabase_url: str
    supabase_anon_key: str
    supabase_role_key: str

    # GitHub App settings (for SSO)
    github_app_id: str | None = None
    github_app_private_key_path: str | None = None
    github_app_installation_id: str | None = None
    github_app_name: str | None = None

    openai_api_key: str

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore
