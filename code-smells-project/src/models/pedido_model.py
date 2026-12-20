"""Acesso a dados de pedidos e itens (JOIN único, sem N+1)."""

_SELECT_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows):
    pedidos = {}
    for row in rows:
        pedido = pedidos.get(row["id"])
        if pedido is None:
            pedido = pedidos[row["id"]] = {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"],
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def listar(db, usuario_id=None):
    if usuario_id is None:
        rows = db.execute(_SELECT_PEDIDOS + " ORDER BY p.id, i.id").fetchall()
    else:
        rows = db.execute(_SELECT_PEDIDOS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)).fetchall()
    return _agrupar(rows)


def existe(db, pedido_id):
    return db.execute("SELECT 1 FROM pedidos WHERE id = ?", (pedido_id,)).fetchone() is not None


def inserir(db, usuario_id, status, total):
    """Deve rodar dentro de transação aberta pelo chamador."""
    return db.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)", (usuario_id, status, total)
    ).lastrowid


def inserir_item(db, pedido_id, produto_id, quantidade, preco_unitario):
    """Deve rodar dentro de transação aberta pelo chamador."""
    db.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def atualizar_status(db, pedido_id, status):
    with db:
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))


def criar_com_itens(db, usuario_id, status, itens, baixar_estoque):
    """Cria pedido, itens e baixa de estoque numa única transação.

    `itens`: lista de dicts com produto_id, quantidade, preco_unitario, nome.
    `baixar_estoque(db, produto_id, quantidade) -> bool`. Se retornar False, levanta
    EstoqueInsuficienteError e a transação inteira sofre rollback.
    """
    total = sum(item["preco_unitario"] * item["quantidade"] for item in itens)
    with db:
        pedido_id = inserir(db, usuario_id, status, total)
        for item in itens:
            if not baixar_estoque(db, item["produto_id"], item["quantidade"]):
                raise EstoqueInsuficienteError(item["nome"])
            inserir_item(db, pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"])
    return pedido_id, total


class EstoqueInsuficienteError(Exception):
    def __init__(self, nome_produto):
        super().__init__(nome_produto)
        self.nome_produto = nome_produto
