"""Emissão de tokens de login assinados (itsdangerous, já incluso no Flask)."""
from itsdangerous import URLSafeTimedSerializer


class TokenService:
    def __init__(self, secret_key):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='task-manager-auth')

    def issue(self, user_id):
        return self._serializer.dumps({'user_id': user_id})
