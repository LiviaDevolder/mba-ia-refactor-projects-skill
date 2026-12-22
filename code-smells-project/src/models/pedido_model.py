"""Acesso a dados de pedidos: criação transacional e listagem sem N+1."""
from src.utils.constants import STATUS_PENDENTE
from src.utils.errors import ValidationError

LISTAGEM_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id, i.id
"""


class PedidoModel:
    def __init__(self, database):
        self.database = database

    def create(self, usuario_id, linhas, total):
        """Pedido + itens + baixa de estoque numa transação; baixa condicional evita estoque negativo."""
        with self.database.transaction() as conn:
            pedido_id = conn.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_PENDENTE, total),
            ).lastrowid
            for linha in linhas:
                conn.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, linha["produto_id"], linha["quantidade"], linha["preco_unitario"]),
                )
                baixa = conn.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND ativo = 1 AND estoque >= ?",
                    (linha["quantidade"], linha["produto_id"], linha["quantidade"]),
                )
                if baixa.rowcount == 0:
                    raise ValidationError("Estoque insuficiente para " + linha["nome"])
            return pedido_id

    def list_with_items(self, usuario_id=None):
        rows = self.database.get().execute(LISTAGEM_SQL, (usuario_id, usuario_id)).fetchall()
        pedidos = {}
        for row in rows:
            pedido = pedidos.get(row["id"])
            if pedido is None:
                pedido = pedidos[row["id"]] = {
                    "id": row["id"], "usuario_id": row["usuario_id"], "status": row["status"],
                    "total": row["total"], "criado_em": row["criado_em"], "itens": [],
                }
            if row["item_id"] is not None:
                pedido["itens"].append({
                    "produto_id": row["produto_id"], "produto_nome": row["produto_nome"],
                    "quantidade": row["quantidade"], "preco_unitario": row["preco_unitario"],
                })
        return list(pedidos.values())

    def update_status(self, pedido_id, status):
        with self.database.transaction() as conn:
            return conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)).rowcount
