"""Rotas HTTP de relatórios (somente admin)."""
from flask import Blueprint, jsonify


def create_relatorio_blueprint(controller, auth):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @auth.require_admin
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True}), 200

    return bp
