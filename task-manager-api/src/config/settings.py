import os
import secrets

DEFAULT_PORT = 5000
DEFAULT_TOKEN_MAX_AGE = 8 * 60 * 60
DEFAULT_MAX_CONTENT_LENGTH = 1024 * 1024


class Settings:
    """Configuração lida do ambiente. Nenhum segredo tem valor literal."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        # Sem SECRET_KEY, uma chave aleatória é gerada: os tokens expiram a cada restart.
        self.SECRET_KEY = env.get('SECRET_KEY') or secrets.token_hex(32)
        self.ADMIN_TOKEN = env.get('ADMIN_TOKEN') or None
        self.DEBUG = env.get('DEBUG', 'false').lower() == 'true'
        self.HOST = env.get('HOST') or '127.0.0.1'
        self.PORT = int(env.get('PORT') or DEFAULT_PORT)
        self.DATABASE_URL = env.get('DATABASE_URL') or 'sqlite:///tasks.db'
        self.CORS_ORIGINS = [o.strip() for o in env.get('CORS_ORIGINS', '').split(',') if o.strip()]
        self.TOKEN_MAX_AGE = int(env.get('TOKEN_MAX_AGE') or DEFAULT_TOKEN_MAX_AGE)
        self.MAX_CONTENT_LENGTH = DEFAULT_MAX_CONTENT_LENGTH
