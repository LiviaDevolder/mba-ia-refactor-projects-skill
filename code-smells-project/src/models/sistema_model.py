from src.database import transaction


class SistemaModel:
    def __init__(self, database):
        self.database = database

    def verificar_conexao(self):
        self.database.connection().execute("SELECT 1")

    def apagar_tudo(self):
        with transaction(self.database.connection()) as db:
            db.execute("DELETE FROM itens_pedido")  # filhos antes dos pais (FKs)
            db.execute("DELETE FROM pedidos")
            db.execute("DELETE FROM produtos")
            db.execute("DELETE FROM usuarios")
