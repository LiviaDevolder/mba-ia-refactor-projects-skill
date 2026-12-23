from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError
from utils.validators import validate_credentials


class AuthController:
    def __init__(self, session, token_service):
        self._session = session
        self._tokens = token_service

    def login(self, payload):
        email, password = validate_credentials(payload)
        user = User.find_by_email(self._session, email)
        if user is None or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return {'user': user.to_dict(), 'token': self._tokens.issue(user)}
