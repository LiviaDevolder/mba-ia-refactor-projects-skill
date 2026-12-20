"""Emissão e verificação de tokens assinados (substitui o 'fake-jwt-token-<id>')."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_SALT = "task-manager-auth"


class AuthService:
    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)
        self.max_age = max_age

    def issue_token(self, user):
        return self._serializer.dumps({"user_id": user.id})

    def user_id_from_token(self, token):
        try:
            data = self._serializer.loads(token, max_age=self.max_age)
        except (BadSignature, SignatureExpired):
            return None
        return data.get("user_id") if isinstance(data, dict) else None
