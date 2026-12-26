"""Autenticação: token de usuário ou ADMIN_TOKEN."""
import hmac
from functools import wraps

from flask import request

from src.controllers.actor import Actor
from src.utils.constants import TIPO_ADMIN
from src.utils.errors import ForbiddenError, UnauthorizedError


class Auth:
    def __init__(self, tokens, usuarios, admin_token):
        self.tokens = tokens
        self.usuarios = usuarios
        self.admin_token = admin_token

    def _eh_admin_token(self, valor):
        return bool(self.admin_token) and hmac.compare_digest(valor.encode(), self.admin_token.encode())

    def actor(self):
        """Actor da requisição, ou None sem credencial. Credencial inválida → 401/403."""
        admin_header = request.headers.get("X-Admin-Token")
        if admin_header:
            if not self._eh_admin_token(admin_header):
                raise ForbiddenError("Acesso negado")
            return Actor(None, True)

        esquema, _, valor = request.headers.get("Authorization", "").partition(" ")
        valor = valor.strip()
        if esquema.lower() != "bearer" or not valor:
            return None
        if self._eh_admin_token(valor):
            return Actor(None, True)
        usuario_id = self.tokens.ler(valor)
        usuario = self.usuarios.buscar_por_id(usuario_id) if usuario_id is not None else None
        if usuario is None:
            raise UnauthorizedError("Token inválido ou expirado")
        return Actor(usuario["id"], usuario["tipo"] == TIPO_ADMIN)

    def require_user(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            actor = self.actor()
            if actor is None:
                raise UnauthorizedError("Autenticação requerida")
            return view(*args, actor=actor, **kwargs)
        return wrapper

    def require_admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            actor = self.actor()
            if actor is None:
                raise UnauthorizedError("Autenticação de administrador requerida")
            if not actor.is_admin:
                raise ForbiddenError("Acesso negado")
            return view(*args, **kwargs)
        return wrapper
