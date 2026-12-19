import secrets
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent.parent


class Settings(BaseSettings):
    """Runtime configuration loaded from the repository-level ``.env`` file."""

    # A random per-process fallback prevents publicly forgeable JWTs. Production
    # deployments should always set SECRET_KEY explicitly for stable sessions.
    SECRET_KEY: str = secrets.token_urlsafe(48)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'mindwatch.db').as_posix()}"
    CORS_ORIGINS: str = "*"
    CORS_ORIGIN_REGEX: str | None = None
    AI_PROVIDER: str = "ollama"
    HF_TOKEN: str | None = Field(default=None, repr=False)
    HF_MODEL: str = "openai/gpt-oss-120b"
    HF_BASE_URL: str = "https://router.huggingface.co/v1"
    HF_TIMEOUT: float = 30.0

    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "qwen3:8b"
    OLLAMA_TIMEOUT: float = 60.0

    GROQ_API_KEY: str | None = Field(default=None, repr=False)
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_TIMEOUT: float = 30.0

    # WhatsApp Alert Configuration (Twilio WhatsApp API / CallMeBot / Meta)
    WHATSAPP_ENABLED: bool = True
    WHATSAPP_TO_NUMBER: str | None = None
    WHATSAPP_ALERT_THRESHOLD: float = 0.68
    WHATSAPP_PROVIDER: str = "twilio"  # "twilio", "callmebot", "meta", "simulation"
    TWILIO_ACCOUNT_SID: str | None = Field(default=None, repr=False)
    TWILIO_AUTH_TOKEN: str | None = Field(default=None, repr=False)
    TWILIO_WHATSAPP_NUMBER: str = "whatsapp:+14155238886"  # Official Twilio Sandbox Number
    TWILIO_CONTENT_SID: str | None = Field(default=None, repr=False)
    CALLMEBOT_API_KEY: str | None = Field(default=None, repr=False)
    TELEGRAM_BOT_TOKEN: str | None = Field(default=None, repr=False)
    TELEGRAM_CHAT_ID: str | None = Field(default=None, repr=False)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
