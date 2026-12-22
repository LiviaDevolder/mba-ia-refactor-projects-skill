"""Acesso a dados de produtos (SQL parametrizado, soft delete via coluna ativo)."""

COLUNAS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def produto_to_dict(row):
    return {coluna: row[coluna] for coluna in COLUNAS}


class ProdutoModel:
    def __init__(self, database):
        self.database = database

    def list_active(self):
        rows = self.database.get().execute("SELECT * FROM produtos WHERE ativo = 1").fetchall()
        return [produto_to_dict(row) for row in rows]

    def find_active(self, produto_id):
        row = self.database.get().execute(
            "SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()
        return produto_to_dict(row) if row else None

    def search(self, termo, categoria=None, preco_min=None, preco_max=None):
        clauses, params = ["ativo = 1"], []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clauses.append("preco <= ?")
            params.append(preco_max)
        sql = "SELECT * FROM produtos WHERE " + " AND ".join(clauses)  # scan-ok: só cláusulas fixas com placeholders ?
        rows = self.database.get().execute(sql, params).fetchall()
        return [produto_to_dict(row) for row in rows]

    def create(self, nome, descricao, preco, estoque, categoria):
        with self.database.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
            return cursor.lastrowid

    def update(self, produto_id, nome, descricao, preco, estoque, categoria):
        with self.database.transaction() as conn:
            conn.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? "
                "WHERE id = ? AND ativo = 1",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )

    def soft_delete(self, produto_id):
        """Itens de pedido continuam apontando para o produto (histórico íntegro)."""
        with self.database.transaction() as conn:
            conn.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))
