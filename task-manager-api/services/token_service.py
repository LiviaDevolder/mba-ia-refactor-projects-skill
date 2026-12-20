"""Emissão e verificação de tokens de autenticação assinados (itsdangerous, já incluso no Flask)."""
from itsdangerous import BadSignature, URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key, max_age_seconds=60 * 60 * 24):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='task-manager-auth')
        self._max_age = max_age_seconds

    def issue(self, user_id):
        return self._serializer.dumps({'user_id': user_id})

    def verify(self, signed_value):
        """Retorna o user_id do token, ou None se for inválido/expirado."""
        try:
            return self._serializer.loads(signed_value, max_age=self._max_age).get('user_id')
        except BadSignature:
            return None
