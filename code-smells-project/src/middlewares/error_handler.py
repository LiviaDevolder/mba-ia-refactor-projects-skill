"""Único ponto que transforma exceções em resposta HTTP, no formato {"erro": ...}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {
    400: "Requisição inválida",
    404: "Recurso não encontrado",
    405: "Método não permitido",
    413: "Requisição grande demais",
    415: "Envie o corpo como application/json",
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def erro_de_dominio(erro):
        corpo = {"erro": erro.mensagem}
        if erro.sucesso is not None:
            corpo["sucesso"] = erro.sucesso
        return jsonify(corpo), erro.status

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        if erro.code < 400:  # redirecionamentos do roteador passam intactos
            return erro
        resposta = jsonify({"erro": MENSAGENS_HTTP.get(erro.code, "Requisição não atendida")})
        cabecalhos = [(k, v) for k, v in erro.get_headers() if k.lower() != "content-type"]
        return resposta, erro.code, cabecalhos

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        logger.exception("Erro inesperado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
