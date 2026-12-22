"""Tokens de usuário assinados com SECRET_KEY e com expiração."""
from itsdangerous import BadSignature, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key, max_age):
        self.serializer = URLSafeTimedSerializer(secret_key, salt="auth")
        self.max_age = max_age

    def issue(self, usuario_id):
        return self.serializer.dumps({"usuario_id": usuario_id})

    def read(self, token):
        """Id do usuário do token, ou None se inválido/expirado."""
        try:
            data = self.serializer.loads(token, max_age=self.max_age)
        except BadSignature:  # inclui SignatureExpired
            return None
        return data.get("usuario_id") if isinstance(data, dict) else None
