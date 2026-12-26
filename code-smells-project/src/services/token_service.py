"""Token de usuário assinado e com expiração."""
from itsdangerous import BadData, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth")
        self.max_age = max_age

    def emitir(self, usuario_id):
        return self._serializer.dumps({"usuario_id": usuario_id})

    def ler(self, token):
        """Id do usuário, ou None se o token é inválido ou expirou."""
        try:
            return self._serializer.loads(token, max_age=self.max_age)["usuario_id"]
        except BadData:
            return None
