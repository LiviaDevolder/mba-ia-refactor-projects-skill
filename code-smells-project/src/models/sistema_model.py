"""Operações sobre o banco como um todo: contagens e reset."""


class SistemaModel:
    def __init__(self, conexao):
        self._conexao = conexao

    def contagens(self):
        linha = self._conexao.execute(
            """
            SELECT (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
            """
        ).fetchone()
        return dict(linha)

    def apagar_tudo(self):
        # Filhos antes dos pais, por causa das FKs.
        self._conexao.execute("DELETE FROM itens_pedido")
        self._conexao.execute("DELETE FROM pedidos")
        self._conexao.execute("DELETE FROM produtos")
        self._conexao.execute("DELETE FROM usuarios")
