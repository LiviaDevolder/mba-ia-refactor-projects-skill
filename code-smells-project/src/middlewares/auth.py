"""Autorização de administrador por token (X-Admin-Token ou Authorization: Bearer)."""
import hmac
from functools import wraps

from flask import current_app, request

from src.utils.errors import ForbiddenError, UnauthorizedError


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = current_app.config["SETTINGS"].ADMIN_TOKEN
        provided = request.headers.get("X-Admin-Token") or \
            request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        if not provided:
            raise UnauthorizedError("Autenticação de administrador requerida")
        if not expected or not hmac.compare_digest(provided.encode(), expected.encode()):
            raise ForbiddenError("Acesso negado")
        return fn(*args, **kwargs)
    return wrapper
