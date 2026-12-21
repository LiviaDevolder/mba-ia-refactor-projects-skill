"""Operações administrativas sobre o banco."""
import sqlite3


def _ocultar_senha(action, tabela, coluna, _banco, _origem):
    """Authorizer do SQLite: qualquer leitura de usuarios.senha devolve NULL."""
    if action == sqlite3.SQLITE_READ and (tabela or "").lower() == "usuarios" and (coluna or "").lower() == "senha":
        return sqlite3.SQLITE_IGNORE
    return sqlite3.SQLITE_OK


def _json_safe(value):
    return value.hex() if isinstance(value, bytes) else value


class AdminModel:
    def __init__(self, db):
        self.db = db

    def reset_all(self):
        with self.db:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                self.db.execute(f"DELETE FROM {tabela}")  # scan-ok: nome de tabela de lista fixa

    def run_read_only(self, sql):
        """Executa uma consulta com a conexão em modo somente leitura e sem acesso às senhas."""
        self.db.set_authorizer(_ocultar_senha)
        self.db.execute("PRAGMA query_only = ON")
        try:
            rows = self.db.execute(sql).fetchall()
        finally:
            self.db.execute("PRAGMA query_only = OFF")
            self.db.set_authorizer(lambda *_: sqlite3.SQLITE_OK)
        return [{coluna: _json_safe(row[coluna]) for coluna in row.keys()} for row in rows]
