"""Settings, read from .env or the environment."""
import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore", env_ignore_empty=True)

    database_url: str
    jwt_secret: str
    school_api_key: str = ""
    frontend_url: str = "http://localhost:5173"
    render_external_url: str = ""  # set by Render
    public_url: str = ""  # set this when using a custom domain
    backup_key: str = ""
    session_hours: int = 12
    admin_login_codes: bool = True  # email administrators a code at sign-in, once email is set up

    resend_api_key: str = ""
    email_from: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_sms_from: str = ""
    twilio_whatsapp_from: str = ""
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def site_url(self) -> str:
        """The address people type in the browser."""
        return (self.public_url or self.render_external_url or self.frontend_url).rstrip("/")

    @property
    def secure_cookies(self) -> bool:
        return self.site_url.startswith("https://")

    @property
    def channels(self) -> dict[str, bool]:
        twilio = bool(self.twilio_account_sid and self.twilio_auth_token)
        return {
            "in_app": True,
            "email": bool(self.resend_api_key and self.email_from),
            "sms": twilio and bool(self.twilio_sms_from),
            "whatsapp": twilio and bool(self.twilio_whatsapp_from),
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


STATIC_DIR = Path(os.environ.get("STATIC_DIR", ROOT / "frontend" / "dist"))
