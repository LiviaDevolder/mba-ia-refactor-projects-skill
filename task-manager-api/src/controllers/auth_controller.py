import hashlib
import hmac
from dataclasses import dataclass

from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy import func

from src.models import User
from src.utils import constants as c
from src.utils import validators
from src.utils.errors import ForbiddenError, UnauthorizedError, ValidationError

INVALID_CREDENTIALS = 'Credenciais inválidas'
INVALID_TOKEN = 'Token inválido ou expirado'
INACTIVE_USER = 'Usuário inativo'


@dataclass(frozen=True)
class Actor:
    """Quem está fazendo a requisição. user_id é None para o ADMIN_TOKEN."""
    user_id: int | None
    is_admin: bool


class AuthController:
    def __init__(self, session, settings):
        self.session = session
        self.settings = settings
        self.serializer = URLSafeTimedSerializer(settings.SECRET_KEY, salt='auth')

    def login(self, payload):
        data = validators.require_object(payload)
        email, password = data.get('email'), data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        email = validators.text(email, c.MAX_STORED_CREDENTIAL_LENGTH)
        password = validators.text(password, c.MAX_STORED_CREDENTIAL_LENGTH, 'Senha inválida')

        user = self._find_by_email(email)
        if user is None or not user.check_password(password):
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError(INACTIVE_USER)
        if user.has_legacy_password():
            user.set_password(password)
            self.session.commit()
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self.serializer.dumps({'user_id': user.id, 'key': self._fingerprint(user)}),
        }

    def is_admin_token(self, token):
        expected = self.settings.ADMIN_TOKEN
        return bool(expected and token) and hmac.compare_digest(token.encode(), expected.encode())

    def authenticate(self, token):
        """Valida um token Bearer (ADMIN_TOKEN ou de usuário) e devolve o Actor."""
        if self.is_admin_token(token):
            return Actor(user_id=None, is_admin=True)
        try:
            data = self.serializer.loads(token, max_age=self.settings.TOKEN_MAX_AGE)
        except BadData:
            raise UnauthorizedError(INVALID_TOKEN)
        user = self.session.get(User, data['user_id'])
        # A impressão do hash invalida o token após troca de senha ou reuso do id.
        if user is None or data['key'] != self._fingerprint(user):
            raise UnauthorizedError(INVALID_TOKEN)
        if not user.active:
            raise ForbiddenError(INACTIVE_USER)
        return Actor(user_id=user.id, is_admin=user.is_admin())

    def _find_by_email(self, email):
        query = self.session.query(User)
        exact = query.filter(User.email == email).first()
        normalized = validators.normalize_email(email)
        return exact or query.filter(func.lower(User.email) == normalized).first()

    @staticmethod
    def _fingerprint(user):
        return hashlib.sha256(user.password.encode()).hexdigest()[:16]
