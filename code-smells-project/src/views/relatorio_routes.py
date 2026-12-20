"""Rotas HTTP de relatórios (administrativos)."""
from flask import Blueprint, jsonify

from src.container import container
from src.middlewares.auth import require_admin

relatorio_bp = Blueprint("relatorios", __name__)


@relatorio_bp.get("/relatorios/vendas")
@require_admin
def relatorio_vendas():
    relatorio = container().relatorio_controller().vendas()
    return jsonify({"dados": relatorio, "sucesso": True}), 200
