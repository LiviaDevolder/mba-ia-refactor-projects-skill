"""Error handler central: exceções de domínio → JSON no formato original {"erro": ...}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

logger = logging.getLogger(__name__)


def _body(message, sucesso=None):
    body = {"erro": message}
    if sucesso is not None:
        body["sucesso"] = sucesso
    return body


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify(_body(err.message, err.sucesso)), err.status

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        message = "Recurso não encontrado" if err.code == 404 else err.description
        return jsonify(_body(message)), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro inesperado")
        return jsonify(_body("Erro interno do servidor")), 500
