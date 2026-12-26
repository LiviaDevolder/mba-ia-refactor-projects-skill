from flask import jsonify
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import ObjectDeletedError, StaleDataError
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

HTTP_MESSAGES = {
    400: 'Requisição inválida',
    404: 'Recurso não encontrado',
    405: 'Método não permitido',
    413: 'Requisição grande demais',
    415: 'Envie o corpo como application/json',
}


def register_error_handlers(app, session):
    def error(message, status):
        return jsonify({'error': message}), status

    @app.errorhandler(AppError)
    def handle_app_error(err):
        session.rollback()
        return error(err.message, err.status)

    @app.errorhandler(IntegrityError)
    @app.errorhandler(ObjectDeletedError)
    @app.errorhandler(StaleDataError)
    def handle_conflict(_err):
        session.rollback()
        return error('O registro foi alterado ou removido; tente novamente', 409)

    @app.errorhandler(HTTPException)
    def handle_http(err):
        response = jsonify({'error': HTTP_MESSAGES.get(err.code, 'Requisição não atendida')})
        response.status_code = err.code
        if getattr(err, 'valid_methods', None):
            response.headers['Allow'] = ', '.join(err.valid_methods)
        return response

    @app.errorhandler(Exception)
    def handle_unexpected(_err):
        session.rollback()
        app.logger.exception('Erro inesperado')
        return error('Erro interno', 500)
