"""Configuração da aplicação lida de variáveis de ambiente (sem segredos literais)."""
import os
import secrets


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """Snapshot das variáveis de ambiente no momento da criação."""

    def __init__(self):
        # Sem SECRET_KEY definida, gera uma chave aleatória por processo (nunca um literal no código).
        self.SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
        self.DEBUG = _env_bool("DEBUG")
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "5000"))
        self.DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
        # Sem ADMIN_TOKEN, as rotas administrativas negam qualquer acesso.
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None
        self.CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
        self.ENVIRONMENT = os.environ.get("APP_ENV", "development")
        self.LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
