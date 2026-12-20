"""Acesso a dados de produtos (SQL parametrizado)."""

_CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def to_dict(row):
    return {campo: row[campo] for campo in _CAMPOS}


def listar(db):
    return [to_dict(row) for row in db.execute("SELECT * FROM produtos").fetchall()]


def buscar_por_id(db, produto_id):
    row = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_ids(db, produto_ids):
    if not produto_ids:
        return {}
    placeholders = ", ".join("?" for _ in produto_ids)
    rows = db.execute(f"SELECT * FROM produtos WHERE id IN ({placeholders})", list(produto_ids)).fetchall()
    return {row["id"]: to_dict(row) for row in rows}


def criar(db, nome, descricao, preco, estoque, categoria):
    with db:
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
    return cursor.lastrowid


def atualizar(db, produto_id, nome, descricao, preco, estoque, categoria):
    with db:
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )


def deletar(db, produto_id):
    # Itens de pedidos antigos são mantidos como histórico (preço unitário congelado no item).
    with db:
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def buscar(db, termo=None, categoria=None, preco_min=None, preco_max=None):
    clausulas, params = [], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    where = " AND ".join(clausulas) or "1=1"
    rows = db.execute(f"SELECT * FROM produtos WHERE {where}", params).fetchall()
    return [to_dict(row) for row in rows]


def baixar_estoque(db, produto_id, quantidade):
    """Baixa condicional; retorna False se não havia estoque suficiente. Deve rodar dentro de transação."""
    cursor = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    return cursor.rowcount == 1
