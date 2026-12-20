"""Rotas HTTP de relatórios (administrativos)."""
from flask import Blueprint, jsonify

from src.controllers.relatorio_controller import RelatorioController
from src.database import get_db
from src.middlewares.auth import require_admin

relatorio_bp = Blueprint("relatorios", __name__)


@relatorio_bp.get("/relatorios/vendas")
@require_admin
def relatorio_vendas():
    return jsonify({"dados": RelatorioController(get_db()).vendas(), "sucesso": True}), 200
