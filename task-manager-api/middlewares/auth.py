"""Autenticação HTTP: Bearer (token de usuário ou ADMIN_TOKEN) ou X-Admin-Token."""
from functools import wraps

from flask import g, request

from utils.actor import Actor
from utils.errors import ForbiddenError, UnauthorizedError


class Auth:
    def __init__(self, controller):
        self.controller = controller

    def current_actor(self):
        admin_token = request.headers.get('X-Admin-Token')
        if admin_token:
            if not self.controller.is_admin_token(admin_token):
                raise ForbiddenError('Acesso negado')
            return Actor(user_id=None, is_admin=True)
        scheme, _, token = request.headers.get('Authorization', '').partition(' ')
        if scheme.lower() != 'bearer' or not token.strip():
            return None
        return self.controller.authenticate(token.strip())

    def optional_actor(self):
        """Para rotas públicas: credencial inválida ou vencida conta como anônimo."""
        try:
            return self.current_actor()
        except (UnauthorizedError, ForbiddenError):
            return None

    def require_user(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.actor = self.current_actor()
            if g.actor is None:
                raise UnauthorizedError('Autenticação requerida')
            return view(*args, **kwargs)
        return wrapper

    def require_admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not g.actor.is_admin:
                raise ForbiddenError('Acesso negado')
            return view(*args, **kwargs)
        return self.require_user(wrapper)
