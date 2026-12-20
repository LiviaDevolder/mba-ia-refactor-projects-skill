"""Configuração da aplicação lida de variáveis de ambiente (com .env opcional)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self):
        # Sem segredo literal: se SECRET_KEY não vier do ambiente, gera uma chave efêmera.
        self.SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
        self.DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///tasks.db")
        self.DEBUG = _env_bool("DEBUG")
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "5000"))
        self.CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
        self.LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

        # Autenticação
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None  # None => só tokens de usuários admin
        self.AUTH_TOKEN_MAX_AGE = int(os.environ.get("AUTH_TOKEN_MAX_AGE", "86400"))

        # E-mail (notificações desativadas quando SMTP_HOST não está definido)
        self.SMTP_HOST = os.environ.get("SMTP_HOST") or None
        self.SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
        self.SMTP_USER = os.environ.get("SMTP_USER") or None
        self.SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD") or None
        self.SMTP_SENDER = os.environ.get("SMTP_SENDER") or self.SMTP_USER
