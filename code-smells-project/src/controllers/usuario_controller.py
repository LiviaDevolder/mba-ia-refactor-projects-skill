import logging

from src.utils.errors import ConflictError, NotFoundError, UnauthorizedError
from src.utils.validators import validar_cadastro, validar_credenciais, validar_id_na_url

logger = logging.getLogger(__name__)

NAO_ENCONTRADO = "Usuário não encontrado"


class UsuarioController:
    def __init__(self, usuarios, tokens, transacao):
        self._usuarios = usuarios
        self._tokens = tokens
        self._transacao = transacao

    def listar(self):
        return self._usuarios.listar()

    def obter(self, usuario_id, ator):
        ator.exigir_dono_ou_admin(usuario_id)
        usuario = self._usuarios.buscar_por_id(validar_id_na_url(usuario_id, NAO_ENCONTRADO))
        if usuario is None:
            raise NotFoundError(NAO_ENCONTRADO)
        return usuario

    def criar(self, payload):
        dados = validar_cadastro(payload)
        senha_hash = self._usuarios.gerar_hash(dados["senha"])  # lento: fora da transação
        with self._transacao():
            if self._usuarios.email_existe(dados["email"]):
                raise ConflictError("Email já cadastrado")
            usuario_id = self._usuarios.criar(dados["nome"], dados["email"], senha_hash)
        logger.info("Usuário %s criado", usuario_id)
        return usuario_id

    def login(self, payload):
        """Devolve (dados do usuário, token)."""
        usuario = self._usuarios.autenticar(*validar_credenciais(payload))
        if usuario is None:
            logger.warning("Tentativa de login recusada")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login do usuário %s", usuario["id"])
        dados = {campo: usuario[campo] for campo in ("id", "nome", "email", "tipo")}
        return dados, self._tokens.emitir(usuario["id"])
