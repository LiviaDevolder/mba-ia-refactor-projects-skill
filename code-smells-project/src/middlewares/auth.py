"""Autenticação por token de usuário (login) ou ADMIN_TOKEN (operação)."""
import hmac
from dataclasses import dataclass
from functools import wraps

from flask import request

from src.utils.constants import TIPO_ADMIN
from src.utils.errors import ForbiddenError, UnauthorizedError

PREFIXO_BEARER = "Bearer "


@dataclass(frozen=True)
class Ator:
    """Quem está fazendo a requisição; usuario_id é None para o ADMIN_TOKEN."""
    usuario_id: int | None
    is_admin: bool

    def exigir_dono_ou_admin(self, usuario_id):
        if not self.is_admin and self.usuario_id != usuario_id:
            raise ForbiddenError("Acesso negado")


class Autenticacao:
    def __init__(self, admin_token, tokens, obter_usuarios):
        self._admin_token = admin_token
        self._tokens = tokens
        self._obter_usuarios = obter_usuarios

    def exigir_usuario(self, view):
        """Exige credencial válida e passa o Ator para a view."""
        @wraps(view)
        def wrapper(*args, **kwargs):
            return view(*args, ator=self._identificar(), **kwargs)
        return wrapper

    def exigir_admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not self._identificar().is_admin:
                raise ForbiddenError("Acesso negado")
            return view(*args, **kwargs)
        return wrapper

    def _identificar(self):
        token_de_operacao = request.headers.get("X-Admin-Token", "")
        if token_de_operacao:
            if not self._confere_admin_token(token_de_operacao):
                raise ForbiddenError("Acesso negado")
            return Ator(usuario_id=None, is_admin=True)

        cabecalho = request.headers.get("Authorization", "")
        token = cabecalho.removeprefix(PREFIXO_BEARER).strip()
        if not cabecalho.startswith(PREFIXO_BEARER) or not token:
            raise UnauthorizedError("Autenticação requerida")
        if self._confere_admin_token(token):
            return Ator(usuario_id=None, is_admin=True)

        usuario = self._obter_usuarios().buscar_por_id(self._tokens.ler(token))
        if usuario is None:
            raise UnauthorizedError("Token inválido ou expirado")
        return Ator(usuario_id=usuario["id"], is_admin=usuario["tipo"] == TIPO_ADMIN)

    def _confere_admin_token(self, token):
        return bool(self._admin_token) and hmac.compare_digest(token.encode(), self._admin_token.encode())
