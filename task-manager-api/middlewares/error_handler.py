import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({'error': error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()  # preserva status e cabeçalhos (ex.: Allow no 405)
        if error.code and error.code >= 400:
            message = 'Recurso não encontrado' if error.code == 404 else error.description
            response.data = app.json.dumps({'error': message})
            response.content_type = 'application/json'
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.exception('Erro inesperado')
        return jsonify({'error': 'Erro interno'}), 500
