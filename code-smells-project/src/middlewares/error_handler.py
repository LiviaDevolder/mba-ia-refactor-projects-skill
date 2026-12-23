"""Error handler central: toda falha vira JSON com a chave "erro"."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {
    400: "Requisição inválida",
    404: "Recurso não encontrado",
    405: "Método não permitido",
    413: "Requisição muito grande",
    415: "Content-Type não suportado",
}


def registrar_error_handlers(app):
    @app.errorhandler(AppError)
    def tratar_erro_de_dominio(erro):
        return jsonify({"erro": erro.mensagem, "sucesso": False}), erro.status

    @app.errorhandler(HTTPException)
    def tratar_erro_http(erro):
        if erro.code is None or erro.code < 400:
            return erro  # redirecionamento de rota
        resposta = erro.get_response()  # preserva cabeçalhos como Allow
        resposta.data = jsonify({"erro": MENSAGENS_HTTP.get(erro.code, erro.name)}).data
        resposta.content_type = "application/json"
        return resposta

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(_erro):
        logger.exception("Erro inesperado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
