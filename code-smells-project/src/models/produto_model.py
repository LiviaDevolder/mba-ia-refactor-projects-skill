"""Acesso a dados de produtos. Produto excluído fica com ativo = 0 e some das leituras."""


class ProdutoModel:
    CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")

    def __init__(self, conexao):
        self._conexao = conexao

    def listar(self):
        return self.buscar()

    def buscar(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        partes, parametros = ["SELECT * FROM produtos WHERE ativo = 1"], []
        if termo:
            partes.append("AND (nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            partes.append("AND categoria = ?")
            parametros.append(categoria)
        if preco_min:
            partes.append("AND preco >= ?")
            parametros.append(preco_min)
        if preco_max:
            partes.append("AND preco <= ?")
            parametros.append(preco_max)
        partes.append("ORDER BY id")
        linhas = self._conexao.execute(" ".join(partes), parametros).fetchall()
        return [self._serializar(linha) for linha in linhas]

    def buscar_por_id(self, produto_id):
        linha = self._conexao.execute(
            "SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()
        return self._serializar(linha) if linha else None

    def criar(self, nome, descricao, preco, estoque, categoria):
        return self._conexao.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        ).lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        """Devolve False se o produto não existe ou está inativo."""
        return self._conexao.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ?"
            " WHERE id = ? AND ativo = 1",
            (nome, descricao, preco, estoque, categoria, produto_id),
        ).rowcount > 0

    def desativar(self, produto_id):
        """Soft delete: preserva o histórico de pedidos. Devolve False se não havia produto ativo."""
        return self._conexao.execute(
            "UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1", (produto_id,)
        ).rowcount > 0

    def baixar_estoque(self, produto_id, quantidade):
        """Devolve False, sem alterar nada, se o estoque não cobre a quantidade."""
        return self._conexao.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade),
        ).rowcount > 0

    def _serializar(self, linha):
        return {campo: linha[campo] for campo in self.CAMPOS}
