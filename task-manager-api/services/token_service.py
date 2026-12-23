import hashlib
import hmac

from itsdangerous import BadSignature, URLSafeTimedSerializer


class TokenService:
    """Emite e valida tokens de usuário assinados e com expiração."""

    def __init__(self, secret_key, max_age):
        self._secret_key = secret_key.encode()
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age

    def issue(self, user):
        return self._serializer.dumps({'user_id': user.id, 'stamp': self._stamp(user)})

    def read_user_id(self, token):
        """Id do usuário, ou None se a assinatura for inválida ou o token expirou."""
        payload = self._load(token)
        return payload['user_id'] if payload else None

    def belongs_to(self, token, user):
        """Falso se a senha mudou, ou se o id foi reaproveitado, após a emissão."""
        payload = self._load(token)
        return bool(payload) and hmac.compare_digest(payload['stamp'], self._stamp(user))

    def _load(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:  # inclui SignatureExpired
            return None

    def _stamp(self, user):
        return hmac.new(self._secret_key, user.password.encode(), hashlib.sha256).hexdigest()[:32]
