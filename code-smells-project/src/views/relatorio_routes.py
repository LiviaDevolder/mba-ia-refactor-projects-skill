from flask import Blueprint, jsonify


def criar_blueprint(controller, auth):
    """controller: função que devolve o RelatorioController da requisição atual."""
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @auth.exigir_admin
    def relatorio_vendas():
        return jsonify({"dados": controller().vendas(), "sucesso": True})

    return bp
