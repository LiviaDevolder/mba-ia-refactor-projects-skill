"""Configuração da aplicação lida de variáveis de ambiente (nenhum segredo literal)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """Valores de configuração. Defaults são seguros para desenvolvimento local."""

    def __init__(self):
        # Sem SECRET_KEY no ambiente, gera uma chave aleatória por processo.
        self.SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
        self.DEBUG = _env_bool("DEBUG", False)
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "5000"))
        self.DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
        # Sem ADMIN_TOKEN configurado, as rotas administrativas negam todo acesso.
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None
        self.CORS_ORIGINS = [
            origin.strip()
            for origin in os.environ.get("CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]
        self.APP_ENV = os.environ.get("APP_ENV", "producao")
        self.LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
