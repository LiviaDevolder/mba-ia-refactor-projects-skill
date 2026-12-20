"""Casos de uso de pedidos."""
from src.utils.errors import NotFoundError, ValidationError
from src.utils.validators import validate_novo_pedido, validate_status_pedido


class PedidoController:
    def __init__(self, pedido_model, produto_model, notification_service):
        self.pedidos = pedido_model
        self.produtos = produto_model
        self.notificacoes = notification_service

    def criar(self, payload):
        usuario_id, itens = validate_novo_pedido(payload)
        produtos = self.produtos.find_many(item["produto_id"] for item in itens)

        total = 0
        itens_precificados = []
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado", sucesso=False)
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"], sucesso=False)
            total = total + (produto["preco"] * item["quantidade"])
            itens_precificados.append({
                **item,
                "preco_unitario": produto["preco"],
                "nome": produto["nome"],
            })

        pedido_id = self.pedidos.create(usuario_id, itens_precificados, total)
        self.notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar_todos(self):
        return self.pedidos.list()

    def listar_por_usuario(self, usuario_id):
        return self.pedidos.list(usuario_id)

    def atualizar_status(self, pedido_id, payload):
        novo_status = validate_status_pedido(payload)
        if not self.pedidos.exists(pedido_id):
            raise NotFoundError("Pedido não encontrado")
        self.pedidos.update_status(pedido_id, novo_status)
        self.notificacoes.status_alterado(pedido_id, novo_status)
