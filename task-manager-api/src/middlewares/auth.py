"""Extrai a credencial do request e delega a validação ao AuthController."""
from functools import wraps

from flask import g, request

from src.controllers.auth_controller import Actor
from src.utils.errors import ForbiddenError, UnauthorizedError


class AuthGuard:
    def __init__(self, auth_controller):
        self.auth = auth_controller

    def current_actor(self):
        """Actor da requisição ou None se não houver credencial."""
        admin_header = request.headers.get('X-Admin-Token')
        if admin_header:
            if not self.auth.is_admin_token(admin_header):
                raise ForbiddenError('Acesso negado')
            return Actor(user_id=None, is_admin=True)
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return None
        return self.auth.authenticate(header.removeprefix('Bearer ').strip())

    def user(self, view):
        """Exige usuário autenticado; deixa o Actor em g.actor."""
        @wraps(view)
        def wrapper(*args, **kwargs):
            actor = self.current_actor()
            if actor is None:
                raise UnauthorizedError('Autenticação requerida')
            g.actor = actor
            return view(*args, **kwargs)
        return wrapper

    def admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            actor = self.current_actor()
            if actor is None:
                raise UnauthorizedError('Autenticação requerida')
            if not actor.is_admin:
                raise ForbiddenError('Acesso negado')
            g.actor = actor
            return view(*args, **kwargs)
        return wrapper
