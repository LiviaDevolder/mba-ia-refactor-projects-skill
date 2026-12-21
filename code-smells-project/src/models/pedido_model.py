"""Acesso a dados de pedidos e itens (transação na criação, JOIN na listagem)."""
from src.utils.constants import SQLITE_INT_MAX, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from src.utils.errors import ValidationError

_LISTAGEM_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id, i.id
"""


class PedidoModel:
    def __init__(self, db):
        self.db = db

    def create(self, usuario_id, itens, total):
        """Grava pedido, itens e baixa de estoque numa única transação.

        `itens`: lista de dicts com produto_id, quantidade, preco_unitario e nome.
        A baixa de estoque é condicional (estoque >= quantidade); se falhar, tudo é desfeito.
        """
        with self.db:
            pedido_id = self.db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_PENDENTE, total),
            ).lastrowid
            for item in itens:
                self.db.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
                )
                atualizado = self.db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                ).rowcount
                if atualizado == 0:
                    raise ValidationError("Estoque insuficiente para " + item["nome"], sucesso=False)
        return pedido_id

    def list(self, usuario_id=None):
        if usuario_id is not None and usuario_id > SQLITE_INT_MAX:
            return []
        rows = self.db.execute(_LISTAGEM_SQL, (usuario_id, usuario_id)).fetchall()
        pedidos = {}
        for row in rows:
            pedido = pedidos.get(row["id"])
            if pedido is None:
                pedido = {
                    "id": row["id"],
                    "usuario_id": row["usuario_id"],
                    "status": row["status"],
                    "total": row["total"],
                    "criado_em": row["criado_em"],
                    "itens": [],
                }
                pedidos[row["id"]] = pedido
            if row["item_id"] is not None:
                pedido["itens"].append({
                    "produto_id": row["produto_id"],
                    "produto_nome": row["produto_nome"] if row["produto_nome"] is not None else "Desconhecido",
                    "quantidade": row["quantidade"],
                    "preco_unitario": row["preco_unitario"],
                })
        return list(pedidos.values())

    def exists(self, pedido_id):
        if pedido_id > SQLITE_INT_MAX:
            return False
        return self.db.execute("SELECT 1 FROM pedidos WHERE id = ?", (pedido_id,)).fetchone() is not None

    def update_status(self, pedido_id, novo_status):
        with self.db:
            self.db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

    def resumo_vendas(self):
        """Agregação única: contagem, soma e contagem por status."""
        row = self.db.execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS pendentes,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS aprovados,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS cancelados
            FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
        return dict(row)
