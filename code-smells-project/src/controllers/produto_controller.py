"""Casos de uso de produtos."""
import logging

from src.utils.errors import NotFoundError
from src.utils.validators import path_id, validate_busca, validate_produto

logger = logging.getLogger(__name__)
NAO_ENCONTRADO = "Produto não encontrado"


class ProdutoController:
    def __init__(self, produto_model):
        self.produtos = produto_model

    def listar(self):
        produtos = self.produtos.list_active()
        logger.info("Listando %s produtos", len(produtos))
        return produtos

    def buscar_por_id(self, produto_id):
        produto = self.produtos.find_active(path_id(produto_id, NAO_ENCONTRADO))
        if not produto:
            raise NotFoundError(NAO_ENCONTRADO)
        return produto

    def buscar(self, args):
        filtros = validate_busca(args)
        return self.produtos.search(**filtros)

    def criar(self, payload):
        dados = validate_produto(payload)
        produto_id = self.produtos.create(**dados)
        logger.info("Produto criado com ID %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, payload):
        self.buscar_por_id(produto_id)
        dados = validate_produto(payload)
        self.produtos.update(produto_id, **dados)

    def deletar(self, produto_id):
        self.buscar_por_id(produto_id)
        self.produtos.soft_delete(produto_id)
        logger.info("Produto %s desativado", produto_id)
