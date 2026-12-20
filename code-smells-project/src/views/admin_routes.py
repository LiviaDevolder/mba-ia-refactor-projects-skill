"""Rotas HTTP administrativas (todas exigem token de administrador)."""
from flask import Blueprint, jsonify, request

from src.controllers.admin_controller import AdminController
from src.database import get_db
from src.middlewares.auth import require_admin

admin_bp = Blueprint("admin", __name__)


@admin_bp.post("/admin/reset-db")
@require_admin
def reset_database():
    AdminController(get_db()).resetar_banco()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


@admin_bp.post("/admin/query")
@require_admin
def executar_query():
    dados = AdminController(get_db()).consultar(request.get_json(silent=True))
    return jsonify({"dados": dados, "sucesso": True}), 200
