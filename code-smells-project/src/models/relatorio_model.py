class RelatorioModel:
    def __init__(self, database):
        self.database = database

    def resumo_por_status(self):
        linhas = self.database.connection().execute(
            "SELECT status, COUNT(*) AS quantidade, SUM(total) AS total FROM pedidos GROUP BY status"
        )
        return {linha["status"]: (linha["quantidade"], linha["total"] or 0) for linha in linhas}
