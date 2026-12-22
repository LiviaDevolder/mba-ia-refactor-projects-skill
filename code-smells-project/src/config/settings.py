"""Configuração da aplicação lida do ambiente (com .env opcional)."""
import os
import secrets

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv é opcional: sem ele, exporte as variáveis no shell
    load_dotenv = None

if load_dotenv is not None:
    load_dotenv()


def _bool(name, default):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


class Settings:
    """Valores de execução. Nenhum segredo literal: SECRET_KEY ausente vira chave aleatória por processo."""

    def __init__(self, **overrides):
        self.SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
        self.DEBUG = _bool("DEBUG", "false")
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "5000"))
        self.DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None  # None => só usuários admin autenticados
        self.TOKEN_MAX_AGE = int(os.environ.get("TOKEN_MAX_AGE", str(8 * 60 * 60)))
        self.CORS_ORIGINS = _list("CORS_ORIGINS")  # vazio => nenhuma origem cruzada liberada
        self.ENVIRONMENT = os.environ.get("ENVIRONMENT", "producao")
        self.LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
        self.SEED_DATABASE = _bool("SEED_DATABASE", "false")  # dados de exemplo só quando ligado explicitamente
        for key, value in overrides.items():
            setattr(self, key, value)
