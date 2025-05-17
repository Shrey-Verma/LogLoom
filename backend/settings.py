from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    mongodb_uri: str
    groq_api_key: str
    twilio_auth_token: str
    twilio_account_sid: str
    twilio_phone_number: str

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore
