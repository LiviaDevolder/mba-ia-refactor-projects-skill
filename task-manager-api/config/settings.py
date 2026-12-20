"""Configuração da aplicação lida de variáveis de ambiente (com .env opcional)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


class Settings:
    """Valores de configuração. Nenhum segredo real fica no código."""

    def __init__(self, **overrides):
        self.SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
        self.DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///tasks.db')
        self.DEBUG = _env_bool('DEBUG', False)
        self.HOST = os.environ.get('HOST', '127.0.0.1')
        self.PORT = int(os.environ.get('PORT', '5000'))
        self.CORS_ORIGINS = [o.strip() for o in os.environ.get('CORS_ORIGINS', '*').split(',') if o.strip()]
        self.ADMIN_TOKEN = os.environ.get('ADMIN_TOKEN') or None
        self.LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
        self.SMTP_HOST = os.environ.get('SMTP_HOST', '')
        self.SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
        self.SMTP_USER = os.environ.get('SMTP_USER', '')
        self.SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
        self.SMTP_SENDER = os.environ.get('SMTP_SENDER', self.SMTP_USER)
        for key, value in overrides.items():
            setattr(self, key, value)

    @property
    def smtp_enabled(self):
        return bool(self.SMTP_HOST)
