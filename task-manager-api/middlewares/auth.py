import hmac
from functools import wraps

from flask import request

from models.user import User
from utils.actor import Actor
from utils.errors import ForbiddenError, UnauthorizedError


class Authenticator:
    """Decorators de rota que identificam quem chama e entregam um Actor ao handler."""

    def __init__(self, session, token_service, admin_token):
        self._session = session
        self._tokens = token_service
        self._admin_token = admin_token

    def optional_user(self, handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            return handler(*args, actor=self._identify(), **kwargs)
        return wrapper

    def require_user(self, handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            return handler(*args, actor=self._require_actor(), **kwargs)
        return wrapper

    def require_admin(self, handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            if not self._require_actor().is_admin:
                raise ForbiddenError('Acesso restrito a administradores')
            return handler(*args, **kwargs)
        return wrapper

    def _require_actor(self):
        actor = self._identify()
        if actor is None:
            raise UnauthorizedError('Autenticação requerida')
        return actor

    def _identify(self):
        admin_header = request.headers.get('X-Admin-Token')
        if admin_header:
            if not self._is_admin_token(admin_header):
                raise ForbiddenError('Acesso negado')
            return Actor(user_id=None, is_admin=True)

        scheme, _, token = request.headers.get('Authorization', '').partition(' ')
        token = token.strip()
        if scheme.lower() != 'bearer' or not token:
            return None
        if self._is_admin_token(token):
            return Actor(user_id=None, is_admin=True)
        return self._actor_from_token(token)

    def _actor_from_token(self, token):
        user_id = self._tokens.read_user_id(token)
        user = User.find_by_id(self._session, user_id) if user_id is not None else None
        if user is None or not self._tokens.belongs_to(token, user):
            raise UnauthorizedError('Token inválido ou expirado')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return Actor(user_id=user.id, is_admin=user.is_admin())

    def _is_admin_token(self, provided):
        return bool(self._admin_token) and hmac.compare_digest(
            provided.encode(), self._admin_token.encode())
