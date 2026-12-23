import logging
import math

from src.utils.errors import NotFoundError, ValidationError
from src.utils.validators import validar_id_na_url, validar_pedido, validar_status

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, pedidos, produtos, usuarios, notificacoes, transacao):
        self._pedidos = pedidos
        self._produtos = produtos
        self._usuarios = usuarios
        self._notificacoes = notificacoes
        self._transacao = transacao

    def criar(self, payload, ator):
        usuario_id, itens = validar_pedido(payload)
        ator.exigir_dono_ou_admin(usuario_id)

        with self._transacao():
            if self._usuarios.buscar_por_id(usuario_id) is None:
                raise ValidationError("Usuário não encontrado")
            itens_com_preco = [self._reservar(item) for item in itens]
            total = sum(item["preco_unitario"] * item["quantidade"] for item in itens_com_preco)
            if not math.isfinite(total):
                raise ValidationError("Total do pedido fora do limite permitido")
            pedido_id = self._pedidos.criar(usuario_id, total, itens_com_preco)

        logger.info("Pedido %s criado", pedido_id)
        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def _reservar(self, item):
        """Baixa o estoque do item e fixa o preço; a transação desfaz tudo se algum item falhar."""
        produto = self._produtos.buscar_por_id(item["produto_id"])
        if produto is None:
            raise ValidationError(f"Produto {item['produto_id']} não encontrado")
        if not self._produtos.baixar_estoque(item["produto_id"], item["quantidade"]):
            raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
        return {**item, "preco_unitario": produto["preco"]}

    def listar_todos(self):
        return self._pedidos.listar()

    def listar_do_usuario(self, usuario_id, ator):
        ator.exigir_dono_ou_admin(usuario_id)
        return self._pedidos.listar(validar_id_na_url(usuario_id, "Usuário não encontrado"))

    def atualizar_status(self, pedido_id, payload):
        status = validar_status(payload)
        nao_encontrado = "Pedido não encontrado"
        if not self._pedidos.atualizar_status(validar_id_na_url(pedido_id, nao_encontrado), status):
            raise NotFoundError(nao_encontrado)
        self._notificacoes.status_alterado(pedido_id, status)
