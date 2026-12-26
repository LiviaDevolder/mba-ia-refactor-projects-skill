from src.controllers.actor import exigir_dono_ou_admin
from src.utils.constants import STATUS_PEDIDO
from src.utils.errors import NotFoundError, ValidationError
from src.utils.validators import require_object, validar_pedido


class PedidoController:
    def __init__(self, pedidos, usuarios, notificacoes):
        self.pedidos = pedidos
        self.usuarios = usuarios
        self.notificacoes = notificacoes

    def criar(self, payload, actor):
        usuario_id, itens = validar_pedido(payload)
        exigir_dono_ou_admin(actor, usuario_id)
        if not self.usuarios.buscar_por_id(usuario_id):
            raise ValidationError("Usuário não encontrado", sucesso=False)
        resultado = self.pedidos.criar(usuario_id, itens)
        self.notificacoes.pedido_criado(resultado["pedido_id"], usuario_id)
        return resultado

    def listar(self, actor):
        """Admin vê todos; os demais, só os próprios."""
        return self.pedidos.listar(None if actor.is_admin else actor.usuario_id)

    def listar_do_usuario(self, usuario_id, actor):
        exigir_dono_ou_admin(actor, usuario_id)
        return self.pedidos.listar(usuario_id)

    def atualizar_status(self, pedido_id, payload):
        status = require_object(payload).get("status", "")
        if status not in STATUS_PEDIDO:
            raise ValidationError("Status inválido")
        if not self.pedidos.atualizar_status(pedido_id, status):
            raise NotFoundError("Pedido não encontrado")
        self.notificacoes.status_alterado(pedido_id, status)
