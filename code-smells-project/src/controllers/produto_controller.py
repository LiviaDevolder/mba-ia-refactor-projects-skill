import logging

from src.utils import constants as c
from src.utils.errors import NotFoundError
from src.utils.validators import texto, validar_filtro_preco, validar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self):
        return self.produtos.listar()

    def obter(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", sucesso=False)
        return produto

    def buscar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.buscar(
            texto(termo, "Termo", c.TERMO_MAX),
            categoria,
            validar_filtro_preco(preco_min, "preco_min"),
            validar_filtro_preco(preco_max, "preco_max"),
        )

    def criar(self, payload):
        produto_id = self.produtos.criar(**validar_produto(payload))
        logger.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, ler_payload):
        self._exigir_existente(produto_id)  # 404 tem precedência sobre erro de validação
        self.produtos.atualizar(produto_id, **validar_produto(ler_payload()))

    def remover(self, produto_id):
        self._exigir_existente(produto_id)
        self.produtos.desativar(produto_id)
        logger.info("Produto %s deletado", produto_id)

    def _exigir_existente(self, produto_id):
        if not self.produtos.buscar_por_id(produto_id):
            raise NotFoundError("Produto não encontrado")
