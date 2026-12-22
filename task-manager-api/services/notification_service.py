"""Notificações por e-mail. O envio é desligado quando SMTP_HOST não está configurado."""
import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class SmtpMailer:
    def __init__(self, host, port, user, password, sender, timeout):
        self.host, self.port = host, port
        self.user, self.password = user, password
        self.sender, self.timeout = sender, timeout

    def send(self, to, subject, body):
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
            server.starttls()
            if self.user:
                server.login(self.user, self.password or "")
            server.send_message(message)


class DisabledMailer:
    def send(self, to, subject, body):
        logger.info("E-mail desativado (SMTP_HOST vazio): '%s' não enviado", subject)


def build_mailer(settings):
    if not settings.smtp_host:
        return DisabledMailer()
    return SmtpMailer(settings.smtp_host, settings.smtp_port, settings.smtp_user,
                      settings.smtp_password, settings.smtp_sender, settings.smtp_timeout)


class NotificationService:
    def __init__(self, mailer):
        self._mailer = mailer

    def task_assigned(self, user, task):
        """Avisa o responsável; falha de envio só é registrada, nunca derruba a requisição."""
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        try:
            self._mailer.send(user.email, subject, body)
        except (smtplib.SMTPException, OSError):
            logger.exception("Falha ao enviar notificação da task %s", task.id)
