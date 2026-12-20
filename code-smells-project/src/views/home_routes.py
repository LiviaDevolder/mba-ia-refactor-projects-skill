"""Rotas HTTP de índice e health check."""
import logging
import sqlite3

from flask import Blueprint, jsonify

from src.container import container
from src.utils.constants import API_VERSION

logger = logging.getLogger(__name__)

home_bp = Blueprint("home", __name__)


@home_bp.get("/")
def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": API_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


@home_bp.get("/health")
def health_check():
    try:
        return jsonify(container().health_controller().status()), 200
    except sqlite3.Error:
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500
