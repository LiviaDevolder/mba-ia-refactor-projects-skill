from flask import Blueprint, jsonify

from src.utils.constants import VERSAO
from src.utils.errors import AppError


def create_blueprint(controller, auth):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO,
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
        try:
            actor = auth.actor()
        except AppError:  # credencial inválida não derruba o monitoramento: trata como anônimo
            actor = None
        corpo, saudavel = controller.health(incluir_contagens=bool(actor and actor.is_admin))
        return jsonify(corpo), 200 if saudavel else 500

    @bp.post("/admin/reset-db")
    @auth.require_admin
    def reset_database():
        controller.resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    return bp
