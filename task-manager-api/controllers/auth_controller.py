import hmac

from database import db
from models import User
from utils.errors import ForbiddenError, UnauthorizedError
from utils.validators import validate_login


class AuthController:
    def __init__(self, session, auth_service, admin_token=None):
        self.session = session
        self.auth_service = auth_service
        self.admin_token = admin_token

    def login(self, payload):
        email, password = validate_login(payload)
        user = self.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()
        if not user or not user.check_password(password):
            raise UnauthorizedError("Credenciais inválidas")
        if not user.active:
            raise ForbiddenError("Usuário inativo")
        return {
            "message": "Login realizado com sucesso",
            "user": user.to_dict(),
            "token": self.auth_service.issue_token(user),
        }

    def is_admin_credential(self, token):
        """Aceita o ADMIN_TOKEN da configuração ou o token assinado de um usuário admin ativo."""
        if self.admin_token and hmac.compare_digest(token, self.admin_token):
            return True
        user_id = self.auth_service.user_id_from_token(token)
        if user_id is None:
            return False
        user = self.session.get(User, user_id)
        return bool(user and user.active and user.is_admin())
