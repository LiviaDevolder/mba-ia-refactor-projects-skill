"""Configuração lida do ambiente. Nenhum segredo literal."""
import os
import secrets


def _flag(nome):
    return os.environ.get(nome, "false").strip().lower() == "true"


class Settings:
    def __init__(self, **overrides):
        self.SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
        self.ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None  # ausente: só usuário admin
        self.DEBUG = _flag("DEBUG")
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "5000"))
        self.DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
        self.CORS_ORIGINS = [
            origem.strip() for origem in os.environ.get("CORS_ORIGINS", "").split(",") if origem.strip()
        ]
        self.SEED_DATABASE = _flag("SEED_DATABASE")
        self.TOKEN_MAX_AGE = int(os.environ.get("TOKEN_MAX_AGE", "3600"))
        for chave, valor in overrides.items():
            setattr(self, chave, valor)
