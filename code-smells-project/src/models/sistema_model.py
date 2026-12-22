"""Operações de sistema: contagens do health, reset e consulta somente leitura."""
import sqlite3

from src.utils.errors import ValidationError


class SistemaModel:
    def __init__(self, database):
        self.database = database

    def counts(self):
        row = self.database.get().execute("""
            SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
        """).fetchone()
        return dict(row)

    def reset(self):
        with self.database.transaction() as conn:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                conn.execute(f"DELETE FROM {tabela}")  # scan-ok: nome de tabela de lista fixa, sem dado externo

    def run_select(self, sql):
        """Executa um único SELECT numa conexão aberta em modo somente leitura."""
        conn = self.database.connect_read_only()
        try:
            return [dict(row) for row in conn.execute(sql).fetchall()]
        except (sqlite3.Error, sqlite3.Warning):
            raise ValidationError("Query inválida")
        finally:
            conn.close()
