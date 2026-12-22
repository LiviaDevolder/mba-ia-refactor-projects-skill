"""Health check e operações administrativas."""
import logging

from src.utils.constants import API_VERSION
from src.utils.errors import ValidationError
from src.utils.validators import as_dict

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, sistema_model, settings):
        self.sistema = sistema_model
        self.settings = settings

    def health(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.sistema.counts(),
            "versao": API_VERSION,
            "ambiente": self.settings.ENVIRONMENT,
        }

    def reset_database(self):
        self.sistema.reset()
        logger.warning("Banco de dados resetado por administrador")

    def executar_query(self, payload):
        sql = as_dict(payload).get("sql", "")
        if not sql:
            raise ValidationError("Query não informada")
        if not isinstance(sql, str):
            raise ValidationError("Query inválida")
        sql = sql.strip().rstrip(";").strip()
        if not sql.upper().startswith("SELECT") or ";" in sql:
            raise ValidationError("Apenas um único SELECT é permitido")
        return self.sistema.run_select(sql)
