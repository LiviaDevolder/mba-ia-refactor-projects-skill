"""Autorização de rotas administrativas via token configurado (ADMIN_TOKEN)."""
import hmac
from functools import wraps

from flask import current_app, request

from src.utils.errors import ForbiddenError, UnauthorizedError


def _token_informado():
    token = request.headers.get("X-Admin-Token")
    if token:
        return token.strip()
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        return authorization.removeprefix("Bearer ").strip()
    return ""


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        esperado = current_app.config["SETTINGS"].ADMIN_TOKEN
        informado = _token_informado()
        if not informado:
            raise UnauthorizedError("Autenticação de administrador requerida")
        if not esperado or not hmac.compare_digest(informado.encode(), esperado.encode()):
            raise ForbiddenError("Acesso negado")
        return view(*args, **kwargs)

    return wrapper
