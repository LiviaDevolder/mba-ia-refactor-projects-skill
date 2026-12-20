"""Operações administrativas sobre o banco."""


class AdminModel:
    def __init__(self, db):
        self.db = db

    def reset_all(self):
        with self.db:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                self.db.execute(f"DELETE FROM {tabela}")  # scan-ok: nome de tabela de lista fixa

    def run_read_only(self, sql):
        """Executa uma consulta com a conexão em modo somente leitura."""
        self.db.execute("PRAGMA query_only = ON")
        try:
            rows = self.db.execute(sql).fetchall()
        finally:
            self.db.execute("PRAGMA query_only = OFF")
        return [dict(row) for row in rows]
