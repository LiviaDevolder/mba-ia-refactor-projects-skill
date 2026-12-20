"""Casos de uso de usuários e login."""
import logging

from src.models import usuario_model
from src.utils.errors import NotFoundError, UnauthorizedError
from src.utils.validators import validate_login, validate_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return usuario_model.listar(self.db)

    def obter(self, usuario_id):
        usuario = usuario_model.buscar_por_id(self.db, usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, payload):
        dados = validate_usuario(payload)
        usuario_id = usuario_model.criar(self.db, dados["nome"], dados["email"], dados["senha"])
        logger.info("Usuário criado com ID %s", usuario_id)
        return usuario_id

    def login(self, payload):
        email, senha = validate_login(payload)
        usuario = usuario_model.autenticar(self.db, email, senha)
        if not usuario:
            logger.info("Falha de login")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login bem-sucedido para usuário %s", usuario["id"])
        return usuario
