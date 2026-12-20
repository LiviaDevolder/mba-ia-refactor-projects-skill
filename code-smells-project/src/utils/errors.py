"""Exceções de domínio convertidas em JSON pelo error handler central."""


class AppError(Exception):
    status = 400

    def __init__(self, message, status=None, sucesso=None):
        super().__init__(message)
        self.message = message
        if status is not None:
            self.status = status
        # Alguns endpoints originais incluem "sucesso": false no corpo de erro; outros não.
        self.sucesso = sucesso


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
