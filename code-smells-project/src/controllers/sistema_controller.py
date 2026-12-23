import logging

from src.utils.constants import VERSAO_API

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, sistema, ambiente, transacao):
        self._sistema = sistema
        self._ambiente = ambiente
        self._transacao = transacao

    def saude(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self._sistema.contagens(),
            "versao": VERSAO_API,
            "ambiente": self._ambiente,
        }

    def resetar_banco(self):
        with self._transacao():
            self._sistema.apagar_tudo()
        logger.warning("Banco de dados resetado")
