"""Operações administrativas (acesso garantido pela rota via require_admin)."""
import logging
import sqlite3

from src.models import admin_model
from src.utils.errors import ValidationError
from src.utils.validators import require_json

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, db):
        self.db = db

    def resetar_banco(self):
        admin_model.resetar(self.db)
        logger.warning("Banco de dados resetado por administrador")

    def consultar(self, payload):
        sql = require_json(payload).get("sql", "")
        if not sql or not isinstance(sql, str):
            raise ValidationError("Query não informada")
        sql = sql.strip().rstrip(";").strip()
        if not sql.upper().startswith("SELECT") or ";" in sql:
            raise ValidationError("Apenas uma única consulta SELECT é permitida")
        try:
            return admin_model.executar_consulta_somente_leitura(self.db, sql)
        except sqlite3.Error as exc:
            logger.info("Consulta administrativa rejeitada: %s", exc)
            raise ValidationError("Consulta inválida")
