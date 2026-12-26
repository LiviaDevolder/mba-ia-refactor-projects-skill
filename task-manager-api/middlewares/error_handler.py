from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

HTTP_MESSAGES = {
    400: 'Requisição inválida',
    404: 'Recurso não encontrado',
    405: 'Método não permitido',
    413: 'Requisição grande demais',
    415: 'Envie o corpo como application/json',
}


def register_error_handlers(app, session):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        session.rollback()
        return jsonify({'error': error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        headers = [header for header in error.get_headers() if header[0].lower() != 'content-type']
        return jsonify({'error': HTTP_MESSAGES.get(error.code, 'Requisição não atendida')}), error.code, headers

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        session.rollback()
        app.logger.exception('Erro inesperado')
        return jsonify({'error': 'Erro interno'}), 500
