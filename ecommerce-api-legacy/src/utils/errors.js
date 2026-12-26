class AppError extends Error {
    constructor(status, message) {
        super(message);
        this.status = status;
    }
}

class ValidationError extends AppError {
    constructor(message = 'Bad Request') { super(400, message); }
}
class UnauthorizedError extends AppError {
    constructor(message = 'Credenciais inválidas') { super(401, message); }
}
class ForbiddenError extends AppError {
    constructor(message = 'Acesso negado') { super(403, message); }
}
class NotFoundError extends AppError {
    constructor(message = 'Recurso não encontrado') { super(404, message); }
}
class TooManyRequestsError extends AppError {
    constructor(message = 'Muitas tentativas, tente novamente mais tarde') { super(429, message); }
}
class ServiceUnavailableError extends AppError {
    constructor(message) { super(503, message); }
}

module.exports = {
    AppError,
    ValidationError,
    UnauthorizedError,
    ForbiddenError,
    NotFoundError,
    TooManyRequestsError,
    ServiceUnavailableError,
};
