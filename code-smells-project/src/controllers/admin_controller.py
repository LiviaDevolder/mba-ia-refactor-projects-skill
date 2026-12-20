"""Operações administrativas (rotas protegidas por require_admin)."""
import logging
import sqlite3

from src.utils.errors import ValidationError

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, admin_model):
        self.admin = admin_model

    def reset_db(self):
        self.admin.reset_all()
        logger.warning("Banco de dados resetado por administrador")

    def consultar(self, payload):
        dados = payload if isinstance(payload, dict) else {}
        sql = dados.get("sql", "")
        if not sql:
            raise ValidationError("Query não informada")
        if not isinstance(sql, str):
            raise ValidationError("Query inválida")

        consulta = sql.strip().rstrip(";").strip()
        if ";" in consulta or not consulta.upper().startswith("SELECT"):
            raise ValidationError("Apenas uma única consulta SELECT é permitida")
        try:
            return self.admin.run_read_only(consulta)
        except sqlite3.Error:
            logger.info("Consulta administrativa inválida rejeitada")
            raise ValidationError("Query inválida")
