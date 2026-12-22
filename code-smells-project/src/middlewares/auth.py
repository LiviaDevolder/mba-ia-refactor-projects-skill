"""Autenticação (token de usuário ou ADMIN_TOKEN) e decorators de autorização."""
import hmac
from dataclasses import dataclass
from functools import wraps

from flask import request

from src.utils.constants import TIPO_ADMIN
from src.utils.errors import ForbiddenError, UnauthorizedError


@dataclass(frozen=True)
class Actor:
    usuario_id: int | None
    is_admin: bool

    def can_access_user(self, usuario_id):
        return self.is_admin or self.usuario_id == usuario_id


class Auth:
    def __init__(self, settings, token_service, usuario_model):
        self.settings = settings
        self.tokens = token_service
        self.usuarios = usuario_model

    def _credential(self):
        explicit = request.headers.get("X-Admin-Token")
        if explicit:
            return explicit
        header = request.headers.get("Authorization", "")
        return header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else None

    def _is_admin_token(self, credential):
        expected = self.settings.ADMIN_TOKEN
        return bool(expected) and hmac.compare_digest(credential.encode(), expected.encode())

    def current_actor(self):
        credential = self._credential()
        if not credential:
            raise UnauthorizedError("Autenticação requerida")
        if self._is_admin_token(credential):
            return Actor(usuario_id=None, is_admin=True)
        usuario_id = self.tokens.read(credential)
        usuario = self.usuarios.find_by_id(usuario_id) if usuario_id else None
        if usuario is None:
            if request.headers.get("X-Admin-Token"):
                raise ForbiddenError("Acesso negado")
            raise UnauthorizedError("Token inválido ou expirado")
        return Actor(usuario_id=usuario["id"], is_admin=usuario["tipo"] == TIPO_ADMIN)

    def require_user(self, fn):
        """Injeta `actor` (usuário autenticado ou admin)."""
        @wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, actor=self.current_actor(), **kwargs)
        return wrapper

    def require_admin(self, fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not self.current_actor().is_admin:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
