import logging
import sqlite3

from src.utils.constants import AMBIENTE, VERSAO

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, sistema, produtos, usuarios, pedidos):
        self.sistema = sistema
        self.produtos = produtos
        self.usuarios = usuarios
        self.pedidos = pedidos

    def health(self, incluir_contagens):
        """(corpo, saudável). Contagens do negócio só para admin."""
        try:
            self.sistema.verificar_conexao()
            corpo = {"status": "ok", "database": "connected", "versao": VERSAO, "ambiente": AMBIENTE}
            if incluir_contagens:
                corpo["counts"] = {
                    "produtos": self.produtos.contar(),
                    "usuarios": self.usuarios.contar(),
                    "pedidos": self.pedidos.contar(),
                }
            return corpo, True
        except sqlite3.Error:
            logger.exception("Health check falhou")
            return {"status": "erro", "detalhes": "Banco de dados indisponível"}, False

    def resetar_banco(self):
        self.sistema.apagar_tudo()
        logger.warning("BANCO DE DADOS RESETADO")
