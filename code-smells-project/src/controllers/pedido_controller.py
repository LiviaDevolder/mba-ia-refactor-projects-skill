"""Casos de uso de pedidos: regra de total, estoque e dono do pedido."""
import logging

from src.utils.errors import ForbiddenError, NotFoundError, ValidationError
from src.utils.validators import path_id, validate_pedido, validate_status

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, pedido_model, produto_model, usuario_model, notification_service):
        self.pedidos = pedido_model
        self.produtos = produto_model
        self.usuarios = usuario_model
        self.notificacoes = notification_service

    def criar(self, payload, actor):
        usuario_id, itens = validate_pedido(payload)
        if not actor.can_access_user(usuario_id):
            raise ForbiddenError("Sem permissão para criar pedido para outro usuário")
        if not self.usuarios.find_by_id(usuario_id):
            raise NotFoundError("Usuário não encontrado")

        quantidade_por_produto = {}
        for item in itens:
            quantidade_por_produto[item["produto_id"]] = (
                quantidade_por_produto.get(item["produto_id"], 0) + item["quantidade"]
            )

        produtos, total = {}, 0
        for item in itens:
            produto = produtos.get(item["produto_id"]) or self.produtos.find_active(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado")
            if produto["estoque"] < quantidade_por_produto[produto["id"]]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"])
            produtos[produto["id"]] = produto
            total = total + (produto["preco"] * item["quantidade"])

        linhas = [{**item, "preco_unitario": produtos[item["produto_id"]]["preco"],
                   "nome": produtos[item["produto_id"]]["nome"]} for item in itens]
        pedido_id = self.pedidos.create(usuario_id, linhas, total)
        self.notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar_todos(self):
        return self.pedidos.list_with_items()

    def listar_do_usuario(self, usuario_id, actor):
        usuario_id = path_id(usuario_id, "Usuário não encontrado")
        if not actor.can_access_user(usuario_id):
            raise ForbiddenError("Sem permissão para acessar pedidos de outro usuário")
        return self.pedidos.list_with_items(usuario_id)

    def atualizar_status(self, pedido_id, payload):
        pedido_id = path_id(pedido_id, "Pedido não encontrado")
        status = validate_status(payload)
        if self.pedidos.update_status(pedido_id, status) == 0:
            raise NotFoundError("Pedido não encontrado")
        self.notificacoes.status_alterado(pedido_id, status)
