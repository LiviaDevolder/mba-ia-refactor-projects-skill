"""Exceções de domínio; o error handler central as converte em JSON."""


class AppError(Exception):
    status = 400

    def __init__(self, mensagem, sucesso=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.sucesso = sucesso  # alguns erros da API original incluem "sucesso": false


class ValidationError(AppError):
    status = 400


class UnauthorizedError(AppError):
    status = 401


class ForbiddenError(AppError):
    status = 403


class NotFoundError(AppError):
    status = 404


class ConflictError(AppError):
    status = 409
