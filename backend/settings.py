from dotenv import load_dotenv
from pydantic import Field, ConfigDict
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
    github_app_name: str | None = None
    github_app_installation_id: str | None = None

    openai_api_key: str

    # Weaviate Configuration
    weaviate_url: str = Field(default="", description="Weaviate cluster URL")
    weaviate_api_key: str = Field(default="", description="Weaviate API key")
    weaviate_timeout: int = Field(default=60, description="Weaviate connection timeout")
    weaviate_batch_size: int = Field(default=100, description="Weaviate batch size for operations")

    model_config = ConfigDict(env_file=".env")


settings = Settings()  # type: ignore
