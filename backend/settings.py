from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    mongodb_uri: str
    llm_api_key: str
    gmail_client_id: str
    gmail_client_secret: str
    base_url: str
    redis_url: str
    supabase_url: str
    supabase_anon_key: str
    supabase_role_key: str

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore
