"""Notificações de pedidos (e-mail/SMS/push simulados via log; trocar por integração real aqui)."""
import logging

from src.utils.constants import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("Notificação [email] pedido %s criado para usuário %s", pedido_id, usuario_id)
        logger.info("Notificação [sms] pedido %s recebido", pedido_id)
        logger.info("Notificação [push] novo pedido %s recebido pelo sistema", pedido_id)

    def status_alterado(self, pedido_id, novo_status):
        if novo_status == STATUS_APROVADO:
            logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
        elif novo_status == STATUS_CANCELADO:
            logger.info("Notificação: pedido %s cancelado, devolver estoque", pedido_id)
