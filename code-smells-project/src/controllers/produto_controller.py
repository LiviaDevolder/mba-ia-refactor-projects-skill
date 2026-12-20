"""Casos de uso de produtos."""
import logging

from src.models import produto_model
from src.utils.errors import NotFoundError
from src.utils.validators import parse_preco_filtro, validate_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return produto_model.listar(self.db)

    def obter(self, produto_id):
        produto = produto_model.buscar_por_id(self.db, produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado")
        return produto

    def criar(self, payload):
        dados = validate_produto(payload)
        produto_id = produto_model.criar(self.db, **dados)
        logger.info("Produto criado com ID %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, payload):
        self.obter(produto_id)
        dados = validate_produto(payload)
        produto_model.atualizar(self.db, produto_id, **dados)

    def deletar(self, produto_id):
        self.obter(produto_id)
        produto_model.deletar(self.db, produto_id)
        logger.info("Produto %s deletado", produto_id)

    def buscar(self, termo, categoria, preco_min, preco_max):
        return produto_model.buscar(
            self.db, termo, categoria, parse_preco_filtro(preco_min), parse_preco_filtro(preco_max)
        )
