"""Configuração da aplicação, lida de variáveis de ambiente (ou do arquivo .env)."""
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'


@dataclass(frozen=True)
class Settings:
    # Sem SECRET_KEY definida, cada processo usa uma chave própria: os tokens
    # deixam de valer no restart, mas nunca são assinados com uma chave pública.
    secret_key: str = field(default_factory=lambda: secrets.token_hex(32), repr=False)
    admin_token: str | None = field(default=None, repr=False)
    token_max_age: int = 3600
    database_url: str = 'sqlite:///tasks.db'
    cors_origins: tuple[str, ...] = ()
    debug: bool = False
    host: str = '127.0.0.1'
    port: int = 5000

    @classmethod
    def from_env(cls):
        load_dotenv(ENV_FILE)
        readers = {
            'secret_key': ('SECRET_KEY', str),
            'admin_token': ('ADMIN_TOKEN', str),
            'token_max_age': ('TOKEN_MAX_AGE', int),
            'database_url': ('DATABASE_URL', str),
            'cors_origins': ('CORS_ORIGINS', _parse_list),
            'debug': ('DEBUG', _parse_bool),
            'host': ('HOST', str),
            'port': ('PORT', int),
        }
        # Variável ausente ou vazia mantém o valor padrão do campo.
        return cls(**{
            name: parse(os.environ[variable])
            for name, (variable, parse) in readers.items()
            if os.environ.get(variable)
        })


def _parse_bool(value):
    return value.strip().lower() == 'true'


def _parse_list(value):
    return tuple(item.strip() for item in value.split(',') if item.strip())
