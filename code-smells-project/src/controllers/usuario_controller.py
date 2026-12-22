"""Casos de uso de usuários e autenticação."""
import logging

from src.utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from src.utils.validators import path_id, validate_login, validate_usuario

logger = logging.getLogger(__name__)
NAO_ENCONTRADO = "Usuário não encontrado"


class UsuarioController:
    def __init__(self, usuario_model, token_service):
        self.usuarios = usuario_model
        self.tokens = token_service

    def listar(self):
        return self.usuarios.list_all()

    def buscar_por_id(self, usuario_id, actor):
        usuario_id = path_id(usuario_id, NAO_ENCONTRADO)
        if not actor.can_access_user(usuario_id):
            raise ForbiddenError("Sem permissão para acessar este usuário")
        usuario = self.usuarios.find_by_id(usuario_id)
        if not usuario:
            raise NotFoundError(NAO_ENCONTRADO)
        return usuario

    def criar(self, payload):
        dados = validate_usuario(payload)
        if self.usuarios.email_exists(dados["email"]):
            raise ConflictError("Email já cadastrado")
        usuario_id = self.usuarios.create(**dados)
        logger.info("Usuário %s criado", usuario_id)
        return usuario_id

    def login(self, payload):
        email, senha = validate_login(payload)
        usuario = self.usuarios.authenticate(email, senha)
        if not usuario:
            logger.info("Falha de login")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login bem-sucedido do usuário %s", usuario["id"])
        return {**usuario, "token": self.tokens.issue(usuario["id"])}
