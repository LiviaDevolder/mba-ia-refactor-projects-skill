"""Configuração lida do ambiente (e do .env, se existir). Nenhum segredo literal."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / '.env')


def _flag(name):
    return os.environ.get(name, 'false').strip().lower() == 'true'


class Settings:
    def __init__(self):
        # Sem SECRET_KEY, gera uma por processo: os tokens deixam de valer no restart.
        self.SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
        self.ADMIN_TOKEN = os.environ.get('ADMIN_TOKEN') or None
        self.TOKEN_MAX_AGE = int(os.environ.get('TOKEN_MAX_AGE') or 8 * 3600)
        self.DATABASE_URL = os.environ.get('DATABASE_URL') or 'sqlite:///tasks.db'
        self.DEBUG = _flag('DEBUG')
        self.HOST = os.environ.get('HOST') or '127.0.0.1'
        self.PORT = int(os.environ.get('PORT') or 5000)
        self.CORS_ORIGINS = [origin.strip() for origin in os.environ.get('CORS_ORIGINS', '').split(',')
                             if origin.strip()]
        self.MAX_CONTENT_LENGTH = 1024 * 1024
        self.SMTP_HOST = os.environ.get('SMTP_HOST') or 'smtp.gmail.com'
        self.SMTP_PORT = int(os.environ.get('SMTP_PORT') or 587)
        self.SMTP_USER = os.environ.get('SMTP_USER') or None
        self.SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD') or None
        self.SEED_DATABASE = _flag('SEED_DATABASE')
