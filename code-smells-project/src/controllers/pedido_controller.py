"""Casos de uso de pedidos."""
import logging

from src.models import pedido_model, produto_model
from src.utils.constants import STATUS_PENDENTE
from src.utils.errors import NotFoundError, ValidationError
from src.utils.validators import validate_pedido, validate_status_pedido

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, db, notifications):
        self.db = db
        self.notifications = notifications

    def criar(self, payload):
        usuario_id, itens = validate_pedido(payload)

        produtos = produto_model.buscar_por_ids(self.db, {item["produto_id"] for item in itens})
        itens_com_preco = []
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"])
            itens_com_preco.append({**item, "preco_unitario": produto["preco"], "nome": produto["nome"]})

        try:
            pedido_id, total = pedido_model.criar_com_itens(
                self.db, usuario_id, STATUS_PENDENTE, itens_com_preco, produto_model.baixar_estoque
            )
        except pedido_model.EstoqueInsuficienteError as exc:
            raise ValidationError("Estoque insuficiente para " + exc.nome_produto)

        self.notifications.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar(self, usuario_id=None):
        return pedido_model.listar(self.db, usuario_id)

    def atualizar_status(self, pedido_id, payload):
        status = validate_status_pedido(payload)
        if not pedido_model.existe(self.db, pedido_id):
            raise NotFoundError("Pedido não encontrado")
        pedido_model.atualizar_status(self.db, pedido_id, status)
        self.notifications.status_alterado(pedido_id, status)
