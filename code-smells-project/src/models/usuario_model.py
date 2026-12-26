from werkzeug.security import check_password_hash, generate_password_hash

from src.database import transaction
from src.utils.constants import ID_MAX

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")  # nunca inclui a senha


def serializar(linha):
    return {campo: linha[campo] for campo in CAMPOS_PUBLICOS}


class UsuarioModel:
    def __init__(self, database):
        self.database = database

    def listar(self):
        return [serializar(linha) for linha in self.database.connection().execute("SELECT * FROM usuarios")]

    def buscar_por_id(self, usuario_id):
        if usuario_id > ID_MAX:
            return None
        linha = self.database.connection().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return serializar(linha) if linha else None

    def autenticar(self, email, senha, email_digitado):
        # Bancos antigos podem ter e-mails repetidos: testa todos os candidatos.
        linhas = self.database.connection().execute(
            "SELECT * FROM usuarios WHERE normalizar_email(email) = ? ORDER BY email = ? DESC, id",
            (email, email_digitado),
        ).fetchall()
        for linha in linhas:
            if linha["senha"] and check_password_hash(linha["senha"], senha):
                return serializar(linha)
        return None

    def criar(self, nome, email, senha, tipo):
        """Retorna o id criado, ou None se o e-mail já existe."""
        senha_hash = generate_password_hash(senha)
        with transaction(self.database.connection()) as db:
            if db.execute("SELECT 1 FROM usuarios WHERE normalizar_email(email) = ?", (email,)).fetchone():
                return None
            return db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            ).lastrowid

    def contar(self):
        return self.database.connection().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
