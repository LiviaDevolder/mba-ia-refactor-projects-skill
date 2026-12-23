"""Emissão e leitura do token de usuário, assinado e com expiração."""
from itsdangerous import BadSignature, URLSafeTimedSerializer

from src.utils.errors import UnauthorizedError


class TokenService:
    def __init__(self, chave, validade_em_segundos):
        self._serializador = URLSafeTimedSerializer(chave, salt="auth-usuario")
        self._validade = validade_em_segundos

    def emitir(self, usuario_id):
        return self._serializador.dumps({"usuario_id": usuario_id})

    def ler(self, token):
        try:
            return self._serializador.loads(token, max_age=self._validade)["usuario_id"]
        except BadSignature:  # inclui SignatureExpired
            raise UnauthorizedError("Token inválido ou expirado") from None
