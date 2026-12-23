from flask import Blueprint, jsonify

from src.utils.constants import VERSAO_API


def criar_blueprint(controller, auth):
    """controller: função que devolve o SistemaController da requisição atual."""
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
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
        return jsonify(controller().saude())

    @bp.post("/admin/reset-db")
    @auth.exigir_admin
    def resetar_banco():
        controller().resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True})

    return bp
