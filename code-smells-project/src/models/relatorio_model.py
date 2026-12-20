"""Agregações de vendas em uma única consulta."""
from src.utils.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE


def totais_vendas(db):
    row = db.execute(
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


def contagens(db):
    row = db.execute(
        "SELECT (SELECT COUNT(*) FROM produtos) AS produtos,"
        " (SELECT COUNT(*) FROM usuarios) AS usuarios,"
        " (SELECT COUNT(*) FROM pedidos) AS pedidos"
    ).fetchone()
    return dict(row)

