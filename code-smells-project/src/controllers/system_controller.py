"""Index e health check."""
import logging
import sqlite3

from src.models import relatorio_model
from src.utils.constants import API_VERSION

logger = logging.getLogger(__name__)


class SystemController:
    def __init__(self, db, environment):
        self.db = db
        self.environment = environment

    def index(self):
        return {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": API_VERSION,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        }

    def health(self):
        """Retorna (saudavel, corpo). Nunca expõe segredos, caminho do banco ou flag de debug."""
        try:
            counts = relatorio_model.contagens(self.db)
        except sqlite3.Error:
            logger.exception("Health check falhou")
            return False, {"status": "erro", "detalhes": "Banco de dados indisponível"}
        return True, {
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": API_VERSION,
            "ambiente": self.environment,
        }
