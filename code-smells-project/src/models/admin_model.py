"""Operações administrativas de banco (somente via rotas protegidas)."""


def resetar(db):
    with db:
        for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
            db.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada do usuário


def executar_consulta_somente_leitura(db, sql):
    """Executa um SELECT com PRAGMA query_only ligado (o SQLite recusa qualquer escrita)."""
    db.execute("PRAGMA query_only = ON")
    try:
        return [dict(row) for row in db.execute(sql).fetchall()]
    finally:
        db.execute("PRAGMA query_only = OFF")
