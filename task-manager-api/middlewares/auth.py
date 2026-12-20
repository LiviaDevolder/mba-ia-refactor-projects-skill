"""Autorização de administrador: header X-Admin-Token ou Authorization: Bearer <token>."""
from functools import wraps

from flask import current_app, request

from utils.errors import ForbiddenError, UnauthorizedError


def _provided_token():
    header = request.headers.get("X-Admin-Token")
    if header:
        return header.strip()
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        return authorization.removeprefix("Bearer ").strip()
    return None


def ensure_admin():
    token = _provided_token()
    if not token:
        raise UnauthorizedError("Autenticação de administrador requerida")
    auth_controller = current_app.extensions["task_manager"]["auth"]
    if not auth_controller.is_admin_credential(token):
        raise ForbiddenError("Acesso negado")


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        ensure_admin()
        return view(*args, **kwargs)

    return wrapper
