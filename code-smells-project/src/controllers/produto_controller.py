"""Casos de uso de produtos."""
import logging

from src.utils.errors import NotFoundError
from src.utils.validators import parse_preco_filtro, validate_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model):
        self.produtos = produto_model

    def listar(self):
        produtos = self.produtos.list_all()
        logger.debug("Listando %d produtos", len(produtos))
        return produtos

    def obter(self, produto_id):
        produto = self.produtos.find_by_id(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado", sucesso=False)
        return produto

    def buscar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.search(
            termo,
            categoria,
            parse_preco_filtro(preco_min),
            parse_preco_filtro(preco_max),
        )

    def criar(self, payload):
        dados = validate_produto(payload)
        produto_id = self.produtos.create(**dados)
        logger.info("Produto criado com ID %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, payload):
        if self.produtos.find_by_id(produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        dados = validate_produto(payload)
        self.produtos.update(produto_id, **dados)

    def deletar(self, produto_id):
        if self.produtos.find_by_id(produto_id) is None:
            raise NotFoundError("Produto não encontrado")
        self.produtos.delete(produto_id)
        logger.info("Produto %s deletado", produto_id)
