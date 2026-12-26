import logging

from src.controllers.actor import exigir_dono_ou_admin
from src.utils import constants as c
from src.utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from src.utils.validators import normalizar_email, require_object, texto

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios, tokens):
        self.usuarios = usuarios
        self.tokens = tokens

    def listar(self):
        return self.usuarios.listar()

    def obter(self, usuario_id, actor):
        exigir_dono_ou_admin(actor, usuario_id)
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, payload, actor):
        dados = require_object(payload)
        if "tipo" in dados and not (actor and actor.is_admin):
            raise ForbiddenError("Só administradores definem o tipo do usuário")
        nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        nome = texto(nome, "Nome", c.NOME_MAX)
        email = normalizar_email(texto(email, "Email", c.EMAIL_MAX))
        senha = texto(senha, "Senha", c.SENHA_MAX)
        if not nome.strip() or not email:
            raise ValidationError("Nome, email e senha são obrigatórios")
        if len(nome.strip()) < c.NOME_MIN:
            raise ValidationError("Nome muito curto")
        if len(email) < c.EMAIL_MIN:
            raise ValidationError("Email muito curto")
        if len(senha) < c.SENHA_MIN:
            raise ValidationError("Senha muito curta")
        tipo = dados.get("tipo", c.TIPO_CLIENTE)
        if tipo not in c.TIPOS_USUARIO:
            raise ValidationError("Tipo de usuário inválido")

        usuario_id = self.usuarios.criar(nome, email, senha, tipo)
        if usuario_id is None:
            raise ConflictError("Email já cadastrado")
        logger.info("Usuário criado: %s", usuario_id)
        return usuario_id

    def login(self, payload):
        dados = require_object(payload)
        email, senha = dados.get("email", ""), dados.get("senha", "")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        # Sem os limites do cadastro: contas antigas podem excedê-los (o corpo já tem tamanho máximo).
        email_digitado = texto(email, "Email", c.CORPO_MAX_BYTES)
        senha = texto(senha, "Senha", c.CORPO_MAX_BYTES)

        usuario = self.usuarios.autenticar(normalizar_email(email_digitado), senha, email_digitado)
        if not usuario:
            logger.info("Login falhou")
            raise UnauthorizedError("Email ou senha inválidos", sucesso=False)
        logger.info("Login bem-sucedido: usuário %s", usuario["id"])
        publico = {campo: usuario[campo] for campo in ("id", "nome", "email", "tipo")}
        return publico, self.tokens.emitir(usuario["id"])
