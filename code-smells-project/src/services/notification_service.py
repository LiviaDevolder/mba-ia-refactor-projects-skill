"""Notificações de pedido (hoje registradas em log; trocar por e-mail/SMS real atrás desta interface)."""
import logging

from src.utils.constants import STATUS_APROVADO, STATUS_CANCELADO


class NotificationService:
    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger(__name__)

    def pedido_criado(self, pedido_id, usuario_id):
        self.logger.info("Notificação (email/sms/push): pedido %s criado para usuário %s", pedido_id, usuario_id)

    def status_alterado(self, pedido_id, status):
        if status == STATUS_APROVADO:
            self.logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
        elif status == STATUS_CANCELADO:
            self.logger.info("Notificação: pedido %s cancelado, devolver estoque", pedido_id)
