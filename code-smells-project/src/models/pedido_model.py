"""Acesso a dados de pedidos e itens. A transação é controlada por quem chama."""
from src.utils.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE


class PedidoModel:
    def __init__(self, conexao):
        self._conexao = conexao

    def criar(self, usuario_id, total, itens):
        pedido_id = self._conexao.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        ).lastrowid
        self._conexao.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]) for item in itens],
        )
        return pedido_id

    def listar(self, usuario_id=None):
        """Pedidos com itens em uma única query; usuario_id filtra pelo dono."""
        linhas = self._conexao.execute(
            """
            SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
                   i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
                   COALESCE(pr.nome, 'Desconhecido') AS produto_nome
            FROM pedidos p
            LEFT JOIN itens_pedido i ON i.pedido_id = p.id
            LEFT JOIN produtos pr ON pr.id = i.produto_id
            WHERE ? IS NULL OR p.usuario_id = ?
            ORDER BY p.id, i.id
            """,
            (usuario_id, usuario_id),
        ).fetchall()

        pedidos = {}
        for linha in linhas:
            pedido = pedidos.setdefault(linha["id"], {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            })
            if linha["item_id"] is not None:
                pedido["itens"].append({
                    "produto_id": linha["produto_id"],
                    "produto_nome": linha["produto_nome"],
                    "quantidade": linha["quantidade"],
                    "preco_unitario": linha["preco_unitario"],
                })
        return list(pedidos.values())

    def atualizar_status(self, pedido_id, status):
        """Devolve False se o pedido não existe."""
        return self._conexao.execute(
            "UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)
        ).rowcount > 0

    def resumo_de_vendas(self):
        linha = self._conexao.execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
            FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
        return dict(linha)
