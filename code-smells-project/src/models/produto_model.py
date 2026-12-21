"""Acesso a dados de produtos (SQL parametrizado)."""
from src.utils.constants import SQLITE_INT_MAX

_CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def produto_to_dict(row):
    return {campo: row[campo] for campo in _CAMPOS}


class ProdutoModel:
    def __init__(self, db):
        self.db = db

    def list_all(self):
        rows = self.db.execute("SELECT * FROM produtos").fetchall()
        return [produto_to_dict(row) for row in rows]

    def find_by_id(self, produto_id):
        if produto_id > SQLITE_INT_MAX:  # fora do alcance de um id do SQLite: não existe
            return None
        row = self.db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return produto_to_dict(row) if row else None

    def find_many(self, produto_ids):
        """Busca vários produtos numa única query; devolve {id: dict}."""
        ids = list(set(produto_ids))
        if not ids:
            return {}
        placeholders = ", ".join("?" for _ in ids)
        rows = self.db.execute(
            f"SELECT * FROM produtos WHERE id IN ({placeholders})", ids  # scan-ok: só placeholders interpolados
        ).fetchall()
        return {row["id"]: produto_to_dict(row) for row in rows}

    def search(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        clauses, params = ["1=1"], []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max:
            clauses.append("preco <= ?")
            params.append(preco_max)
        query = "SELECT * FROM produtos WHERE " + " AND ".join(clauses)  # scan-ok: cláusulas fixas com placeholders
        return [produto_to_dict(row) for row in self.db.execute(query, params).fetchall()]

    def create(self, nome, descricao, preco, estoque, categoria):
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
        return cursor.lastrowid

    def update(self, produto_id, nome, descricao, preco, estoque, categoria):
        with self.db:
            self.db.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )

    def delete(self, produto_id):
        with self.db:
            self.db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
