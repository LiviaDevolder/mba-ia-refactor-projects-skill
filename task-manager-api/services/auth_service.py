"""Emissão e verificação de credenciais (token de usuário assinado e ADMIN_TOKEN)."""
import hmac
from dataclasses import dataclass

from itsdangerous import BadSignature, URLSafeTimedSerializer

from utils.errors import UnauthorizedError


@dataclass(frozen=True)
class Actor:
    """Quem está fazendo a requisição. user_id é None quando autenticado só pelo ADMIN_TOKEN."""
    user_id: int | None
    is_admin: bool

    def can_act_for(self, user_id):
        return self.is_admin or (self.user_id is not None and self.user_id == user_id)


class TokenService:
    SALT = "task-manager-auth"

    def __init__(self, secret_key, max_age, admin_token=None):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=self.SALT)
        self._max_age = max_age
        self._admin_token = admin_token

    def issue(self, user_id):
        return self._serializer.dumps({"user_id": user_id})

    def verify(self, token):
        """Devolve o user_id do token; assinatura inválida ou expirada → 401."""
        try:
            data = self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:  # inclui SignatureExpired
            raise UnauthorizedError("Token inválido ou expirado")
        user_id = data.get("user_id") if isinstance(data, dict) else None
        if not isinstance(user_id, int):
            raise UnauthorizedError("Token inválido ou expirado")
        return user_id

    def is_admin_token(self, token):
        if not self._admin_token or not token:
            return False
        return hmac.compare_digest(token.encode(), self._admin_token.encode())
