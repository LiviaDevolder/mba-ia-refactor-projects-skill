"""Envio de notificações por e-mail. Sem estado; transporte SMTP configurável e injetável."""
import logging
import smtplib

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, settings, smtp_factory=smtplib.SMTP):
        self._settings = settings
        self._smtp_factory = smtp_factory

    def send_email(self, to, subject, body):
        if not self._settings.smtp_enabled:
            logger.debug('SMTP não configurado; e-mail para %s não enviado', to)
            return False
        try:
            with self._smtp_factory(self._settings.SMTP_HOST, self._settings.SMTP_PORT) as server:
                server.starttls()
                if self._settings.SMTP_USER:
                    server.login(self._settings.SMTP_USER, self._settings.SMTP_PASSWORD)
                message = f"Subject: {subject}\n\n{body}"
                server.sendmail(self._settings.SMTP_SENDER, to, message)
            logger.info('E-mail enviado para %s', to)
            return True
        except (smtplib.SMTPException, OSError):
            logger.exception('Falha ao enviar e-mail para %s', to)
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        return self.send_email(user.email, subject, body)

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        return self.send_email(user.email, subject, body)
