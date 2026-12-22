"""Autenticação: token de usuário (Authorization: Bearer) ou ADMIN_TOKEN (X-Admin-Token / Bearer)."""
from functools import wraps

from flask import current_app, request

from services.auth_service import Actor
from utils.errors import ForbiddenError, UnauthorizedError


def _container():
    return current_app.extensions["container"]


def _provided_token():
    admin_header = request.headers.get("X-Admin-Token", "").strip()
    if admin_header:
        return admin_header
    auth = request.headers.get("Authorization", "")
    return auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""


def current_actor():
    """Actor da requisição, ou None se nenhuma credencial foi enviada."""
    token = _provided_token()
    if not token:
        return None
    container = _container()
    if container.tokens.is_admin_token(token):
        return Actor(user_id=None, is_admin=True)
    user = container.users.authenticated_user(token)
    return Actor(user_id=user.id, is_admin=user.is_admin())


def optional_user(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, actor=current_actor(), **kwargs)
    return wrapper


def require_user(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        actor = current_actor()
        if actor is None:
            raise UnauthorizedError("Autenticação requerida")
        return fn(*args, actor=actor, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        actor = current_actor()
        if actor is None:
            raise UnauthorizedError("Autenticação de administrador requerida")
        if not actor.is_admin:
            raise ForbiddenError("Acesso negado")
        return fn(*args, **kwargs)
    return wrapper
