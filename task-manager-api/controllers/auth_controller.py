import hashlib
import hmac

from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy import func, select

from models.user import User
from utils import validators
from utils.actor import Actor
from utils.errors import ForbiddenError, UnauthorizedError, ValidationError

INVALID_TOKEN = 'Token inválido ou expirado'
INVALID_CREDENTIALS = 'Credenciais inválidas'


class AuthController:
    def __init__(self, session, secret_key, token_max_age, admin_token):
        self.session = session
        self.secret_key = secret_key
        self.token_max_age = token_max_age
        self.admin_token = admin_token
        self.serializer = URLSafeTimedSerializer(secret_key, salt='auth')

    def login(self, payload):
        data = validators.require_object(payload)
        email, password = data.get('email'), data.get('password')
        required = 'Email e senha são obrigatórios'
        if not email or not password:
            raise ValidationError(required)
        email = validators.normalize_email(validators.text(email, required))
        password = validators.text(password, required)

        # Bancos antigos podem ter e-mails que diferem só por maiúsculas.
        candidates = self.session.scalars(
            select(User).where(func.lower(func.trim(User.email)) == email).order_by(User.id))
        user = next((candidate for candidate in candidates if candidate.check_password(password)), None)
        if user is None:
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.has_legacy_password():
            user.set_password(password)
            self.session.commit()
        return user, self._issue_token(user)

    def is_admin_token(self, token):
        return bool(self.admin_token) and hmac.compare_digest(token.encode(), self.admin_token.encode())

    def authenticate(self, token):
        if self.is_admin_token(token):
            return Actor(user_id=None, is_admin=True)
        try:
            data = self.serializer.loads(token, max_age=self.token_max_age)
        except BadData:
            raise UnauthorizedError(INVALID_TOKEN)
        user = self.session.get(User, data['user_id'])
        # A marca da senha invalida o token após troca de senha ou reuso do id.
        if user is None or not hmac.compare_digest(data['key'], self._password_mark(user)):
            raise UnauthorizedError(INVALID_TOKEN)
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return Actor(user_id=user.id, is_admin=user.is_admin())

    def _issue_token(self, user):
        return self.serializer.dumps({'user_id': user.id, 'key': self._password_mark(user)})

    def _password_mark(self, user):
        return hmac.new(self.secret_key.encode(), user.password.encode(), hashlib.sha256).hexdigest()[:32]
