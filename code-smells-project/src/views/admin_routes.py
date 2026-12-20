"""Rotas HTTP administrativas (protegidas por require_admin)."""
from flask import Blueprint, jsonify, request

from src.container import container
from src.middlewares.auth import require_admin

admin_bp = Blueprint("admin", __name__)


@admin_bp.post("/admin/reset-db")
@require_admin
def reset_database():
    container().admin_controller().reset_db()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


@admin_bp.post("/admin/query")
@require_admin
def executar_query():
    dados = container().admin_controller().consultar(request.get_json(silent=True))
    return jsonify({"dados": dados, "sucesso": True}), 200
