from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    MEETING_BASE_URL: str
    DEEPGRAM_API_KEY: str
    GROQ_API_KEY: str

    # JAAS (Jitsi as a Service)
    JAAS_APP_ID: str
    JAAS_API_KEY_ID: str
    JAAS_PRIVATE_KEY_PATH: str

    # SMTP
    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_FROM_EMAIL: str

    # Frontend
    FRONTEND_URL: str

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        extra="ignore",
    )


settings = Settings()