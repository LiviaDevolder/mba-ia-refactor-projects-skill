from src.database import transaction
from src.utils.constants import ID_MAX, STATUS_PENDENTE
from src.utils.errors import ValidationError
from src.utils.numbers import finito

CONSULTA_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.id AS produto_existente, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (:usuario_id IS NULL OR p.usuario_id = :usuario_id)
    ORDER BY p.id, i.id
"""


class PedidoModel:
    def __init__(self, database):
        self.database = database

    def listar(self, usuario_id=None):
        if usuario_id is not None and usuario_id > ID_MAX:
            return []
        linhas = self.database.connection().execute(CONSULTA_PEDIDOS, {"usuario_id": usuario_id})
        pedidos = {}
        for linha in linhas:
            pedido = pedidos.setdefault(linha["id"], {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": finito(linha["total"]),
                "criado_em": linha["criado_em"],
                "itens": [],
            })
            if linha["item_id"] is not None:
                existe = linha["produto_existente"] is not None
                pedido["itens"].append({
                    "produto_id": linha["produto_id"],
                    "produto_nome": linha["produto_nome"] if existe else "Desconhecido",
                    "quantidade": linha["quantidade"],
                    "preco_unitario": finito(linha["preco_unitario"]),
                })
        return list(pedidos.values())

    def criar(self, usuario_id, itens):
        """Pedido, itens e baixa de estoque numa única transação."""
        with transaction(self.database.connection()) as db:
            total = 0
            linhas = []
            for item in itens:
                produto_id, quantidade = item["produto_id"], item["quantidade"]
                produto = db.execute(
                    "SELECT nome, preco FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
                ).fetchone()
                if produto is None:
                    raise ValidationError(f"Produto {produto_id} não encontrado", sucesso=False)
                baixa = db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (quantidade, produto_id, quantidade),
                )
                if baixa.rowcount == 0:
                    raise ValidationError(f"Estoque insuficiente para {produto['nome']}", sucesso=False)
                total += produto["preco"] * quantidade
                linhas.append((produto_id, quantidade, produto["preco"]))

            if finito(total) is None:
                raise ValidationError("Total do pedido inválido", sucesso=False)
            pedido_id = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_PENDENTE, total),
            ).lastrowid
            db.executemany(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                [(pedido_id, *linha) for linha in linhas],
            )
        return {"pedido_id": pedido_id, "total": total}

    def atualizar_status(self, pedido_id, status):
        """Retorna False se o pedido não existe."""
        if pedido_id > ID_MAX:
            return False
        cursor = self.database.connection().execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
        return cursor.rowcount > 0

    def contar(self):
        return self.database.connection().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
