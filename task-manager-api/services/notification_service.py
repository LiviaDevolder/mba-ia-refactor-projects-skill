"""Envio de notificações por e-mail. Sem estado; transporte SMTP configurável e injetável."""
import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 10


class NotificationService:
    def __init__(self, settings, smtp_factory=smtplib.SMTP):
        self._settings = settings
        self._smtp_factory = smtp_factory

    def send_email(self, to, subject, body):
        """Envia o e-mail e devolve se deu certo. Falha de envio é logada, nunca propagada."""
        if not self._settings.smtp_enabled:
            logger.debug('SMTP não configurado; e-mail para %s não enviado', to)
            return False
        try:
            message = EmailMessage()
            message['Subject'] = ' '.join(subject.split())  # sem quebras de linha: evita injeção de cabeçalho
            message['From'] = self._settings.SMTP_SENDER
            message['To'] = to
            message.set_content(body)
            with self._smtp_factory(self._settings.SMTP_HOST, self._settings.SMTP_PORT,
                                    timeout=SMTP_TIMEOUT_SECONDS) as server:
                server.starttls()
                if self._settings.SMTP_USER:
                    server.login(self._settings.SMTP_USER, self._settings.SMTP_PASSWORD)
                server.send_message(message)
            logger.info('E-mail enviado para %s', to)
            return True
        except (smtplib.SMTPException, OSError, ValueError):
            logger.exception('Falha ao enviar e-mail para %s', to)
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        return self.send_email(user.email, subject, body)
