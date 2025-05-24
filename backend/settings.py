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

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore
