"""Casos de uso de usuários e login."""
import logging

from src.utils.errors import ConflictError, NotFoundError, UnauthorizedError
from src.utils.validators import validate_login, validate_novo_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model):
        self.usuarios = usuario_model

    def listar(self):
        return self.usuarios.list_all()

    def obter(self, usuario_id):
        usuario = self.usuarios.find_by_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, payload):
        dados = validate_novo_usuario(payload)
        if self.usuarios.email_exists(dados["email"]):
            raise ConflictError("Email já cadastrado")
        usuario_id = self.usuarios.create(dados["nome"], dados["email"], dados["senha"])
        logger.info("Usuário %s criado", usuario_id)
        return usuario_id

    def login(self, payload):
        email, senha = validate_login(payload)
        usuario = self.usuarios.authenticate(email, senha)
        if usuario is None:
            logger.info("Tentativa de login falhou")
            raise UnauthorizedError("Email ou senha inválidos", sucesso=False)
        logger.info("Login bem-sucedido para usuário %s", usuario["id"])
        return usuario
