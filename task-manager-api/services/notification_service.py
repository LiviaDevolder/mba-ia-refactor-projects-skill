"""Aviso por e-mail de task atribuída. Desligado sem SMTP_USER e SMTP_PASSWORD."""
import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)
SMTP_TIMEOUT_SECONDS = 5


class NotificationService:
    def __init__(self, host, port, user, password):
        self.host = host
        self.port = port
        self.user = user
        self.password = password

    @property
    def enabled(self):
        return bool(self.user and self.password)

    def notify_task_assigned(self, recipient, task):
        if not self.enabled:
            return
        try:
            message = EmailMessage()
            message['From'] = self.user
            message['To'] = recipient.email
            message['Subject'] = f'Nova task atribuída: {task.title}'
            message.set_content(
                f"Olá {recipient.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f'Prioridade: {task.priority}\nStatus: {task.status}')
            with smtplib.SMTP(self.host, self.port, timeout=SMTP_TIMEOUT_SECONDS) as server:
                server.starttls()
                server.login(self.user, self.password)
                server.send_message(message)
        except Exception:
            # O aviso é efeito colateral: falha de e-mail não derruba a requisição.
            logger.exception('Falha ao enviar e-mail da task %s', task.id)
