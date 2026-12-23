"""Configuração da aplicação, lida do ambiente (e do arquivo .env, se existir)."""
import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

RAIZ_DO_PROJETO = Path(__file__).resolve().parents[2]


def _booleano(nome):
    return os.environ.get(nome, "false").strip().lower() == "true"


def _lista(nome):
    return [valor.strip() for valor in os.environ.get(nome, "").split(",") if valor.strip()]


class Settings:
    def __init__(self):
        load_dotenv(RAIZ_DO_PROJETO / ".env")

        self.SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()
        if not self.SECRET_KEY:
            self.SECRET_KEY = secrets.token_hex(32)
            logger.warning("SECRET_KEY não definida: usando chave aleatória, os tokens expiram no restart")

        # Vazio => nenhum acesso por token de operação.
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "").strip()
        self.TOKEN_MAX_AGE = int(os.environ.get("TOKEN_MAX_AGE") or 3600)

        self.DEBUG = _booleano("DEBUG")
        self.HOST = os.environ.get("HOST") or "127.0.0.1"
        self.PORT = int(os.environ.get("PORT") or 5000)
        self.ENVIRONMENT = os.environ.get("ENVIRONMENT") or "producao"
        self.CORS_ORIGINS = _lista("CORS_ORIGINS")

        self.DATABASE_PATH = os.environ.get("DATABASE_PATH") or "loja.db"
        self.SEED_DATABASE = _booleano("SEED_DATABASE")
