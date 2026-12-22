"""Handler central: exceções de domínio e do framework viram JSON {'error': ...}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from utils.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        db.session.rollback()
        return jsonify({'error': err.message}), err.status

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        messages = {400: 'Dados inválidos', 404: 'Recurso não encontrado'}
        return jsonify({'error': messages.get(err.code, err.description)}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        db.session.rollback()
        logger.exception("Erro inesperado")
        return jsonify({'error': 'Erro interno'}), 500
