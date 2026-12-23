import logging

from src.utils.errors import NotFoundError
from src.utils.validators import validar_filtro_numerico, validar_id_na_url, validar_produto

logger = logging.getLogger(__name__)

NAO_ENCONTRADO = "Produto não encontrado"


class ProdutoController:
    def __init__(self, produtos):
        self._produtos = produtos

    def listar(self):
        return self._produtos.listar()

    def buscar(self, termo, categoria, preco_min, preco_max):
        return self._produtos.buscar(
            termo,
            categoria,
            validar_filtro_numerico(preco_min, "preco_min"),
            validar_filtro_numerico(preco_max, "preco_max"),
        )

    def obter(self, produto_id):
        produto = self._produtos.buscar_por_id(validar_id_na_url(produto_id, NAO_ENCONTRADO))
        if produto is None:
            raise NotFoundError(NAO_ENCONTRADO)
        return produto

    def criar(self, payload):
        produto_id = self._produtos.criar(**validar_produto(payload))
        logger.info("Produto %s criado", produto_id)
        return produto_id

    def atualizar(self, produto_id, payload):
        self.obter(produto_id)
        if not self._produtos.atualizar(produto_id, **validar_produto(payload)):
            raise NotFoundError(NAO_ENCONTRADO)

    def deletar(self, produto_id):
        if not self._produtos.desativar(validar_id_na_url(produto_id, NAO_ENCONTRADO)):
            raise NotFoundError(NAO_ENCONTRADO)
        logger.info("Produto %s deletado", produto_id)
