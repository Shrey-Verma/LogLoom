from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    base_url: str = "http://localhost:8000"
    
    # Gmail settings
    gmail_client_id: str | None = None
    gmail_client_secret: str | None = None
    
    # Git settings
    git_client_id: str | None = None
    git_client_secret: str | None = None

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings() 