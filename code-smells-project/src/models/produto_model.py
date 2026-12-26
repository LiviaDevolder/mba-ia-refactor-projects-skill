from src.utils.constants import ID_MAX

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def serializar(linha):
    return {campo: linha[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, database):
        self.database = database

    def listar(self):
        linhas = self.database.connection().execute("SELECT * FROM produtos WHERE ativo = 1")
        return [serializar(linha) for linha in linhas]

    def buscar_por_id(self, produto_id):
        if produto_id > ID_MAX:
            return None
        linha = self.database.connection().execute(
            "SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()
        return serializar(linha) if linha else None

    def buscar(self, termo, categoria=None, preco_min=None, preco_max=None):
        condicoes, parametros = ["ativo = 1"], []
        if termo:
            condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            condicoes.append("categoria = ?")
            parametros.append(categoria)
        if preco_min:
            condicoes.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max:
            condicoes.append("preco <= ?")
            parametros.append(preco_max)
        sql = "SELECT * FROM produtos WHERE " + " AND ".join(condicoes)  # scan-ok: só trechos fixos com placeholders
        return [serializar(linha) for linha in self.database.connection().execute(sql, parametros)]

    def criar(self, nome, descricao, preco, estoque, categoria):
        return self.database.connection().execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        ).lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        self.database.connection().execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )

    def desativar(self, produto_id):
        """Soft delete: o histórico de pedidos continua apontando para o produto."""
        self.database.connection().execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))

    def contar(self):
        return self.database.connection().execute("SELECT COUNT(*) FROM produtos WHERE ativo = 1").fetchone()[0]
