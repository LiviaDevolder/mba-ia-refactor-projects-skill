"""Rotas de índice, health check e administração."""
from flask import Blueprint, jsonify, request

from src.utils.constants import API_VERSION


def create_sistema_blueprint(controller, auth):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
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

    @bp.get("/health")
    def health_check():
        return jsonify(controller.health()), 200

    @bp.post("/admin/reset-db")
    @auth.require_admin
    def reset_database():
        controller.reset_database()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    @bp.post("/admin/query")
    @auth.require_admin
    def executar_query():
        dados = controller.executar_query(request.get_json(silent=True))
        return jsonify({"dados": dados, "sucesso": True}), 200

    return bp
