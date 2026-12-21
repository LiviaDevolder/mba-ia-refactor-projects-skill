"""Autorização de endpoints administrativos via token da configuração (ADMIN_TOKEN)."""
import hmac
from functools import wraps

from flask import current_app, request

from utils.errors import ForbiddenError, UnauthorizedError


def _provided_token():
    header = request.headers.get('X-Admin-Token')
    if header:
        return header.strip()
    authorization = request.headers.get('Authorization', '')
    return authorization.removeprefix('Bearer ').strip()


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config['SETTINGS'].ADMIN_TOKEN
        provided = _provided_token()
        if not provided:
            raise UnauthorizedError('Autenticação de administrador requerida')
        if not expected or not hmac.compare_digest(provided.encode(), expected.encode()):
            raise ForbiddenError('Acesso negado')
        return view(*args, **kwargs)
    return wrapper
