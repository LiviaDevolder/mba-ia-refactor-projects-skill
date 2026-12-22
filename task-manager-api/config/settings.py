"""Configuração da aplicação lida do ambiente (com .env opcional)."""
import os
import secrets
from dataclasses import dataclass, field

from dotenv import load_dotenv


def _bool(value, default=False):
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _list(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///tasks.db"
    secret_key: str = field(default_factory=lambda: secrets.token_hex(32))
    debug: bool = False
    host: str = "127.0.0.1"
    port: int = 5000
    cors_origins: tuple = ("http://localhost:3000",)
    admin_token: str | None = None
    token_max_age: int = 8 * 60 * 60
    log_level: str = "INFO"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_sender: str | None = None
    smtp_timeout: float = 10.0


def load_settings() -> Settings:
    """Carrega o .env (se existir) e monta as configurações a partir do ambiente."""
    load_dotenv()
    env = os.environ
    return Settings(
        database_url=env.get("DATABASE_URL", Settings.database_url),
        secret_key=env.get("SECRET_KEY") or secrets.token_hex(32),
        debug=_bool(env.get("DEBUG")),
        host=env.get("HOST", Settings.host),
        port=int(env.get("PORT", Settings.port)),
        cors_origins=tuple(_list(env.get("CORS_ORIGINS", ",".join(Settings.cors_origins)))),
        admin_token=env.get("ADMIN_TOKEN") or None,
        token_max_age=int(env.get("TOKEN_MAX_AGE", Settings.token_max_age)),
        log_level=env.get("LOG_LEVEL", Settings.log_level).upper(),
        smtp_host=env.get("SMTP_HOST") or None,
        smtp_port=int(env.get("SMTP_PORT", Settings.smtp_port)),
        smtp_user=env.get("SMTP_USER") or None,
        smtp_password=env.get("SMTP_PASSWORD") or None,
        smtp_sender=env.get("SMTP_SENDER") or env.get("SMTP_USER") or None,
        smtp_timeout=float(env.get("SMTP_TIMEOUT", Settings.smtp_timeout)),
    )
