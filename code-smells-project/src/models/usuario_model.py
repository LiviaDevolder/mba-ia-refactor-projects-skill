"""Acesso a dados de usuários. A senha nunca sai deste módulo em texto ou hash."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import SQLITE_INT_MAX, TIPO_USUARIO_PADRAO


def usuario_to_dict(row):
    """Serialização pública: sem o campo senha."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


class UsuarioModel:
    def __init__(self, db):
        self.db = db

    def list_all(self):
        rows = self.db.execute("SELECT * FROM usuarios").fetchall()
        return [usuario_to_dict(row) for row in rows]

    def find_by_id(self, usuario_id):
        if usuario_id > SQLITE_INT_MAX:
            return None
        row = self.db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return usuario_to_dict(row) if row else None

    def email_exists(self, email):
        return self.db.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone() is not None

    def authenticate(self, email, senha):
        """Busca por e-mail e verifica o hash na aplicação; devolve dados públicos ou None."""
        row = self.db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
        if row is None or not row["senha"] or not check_password_hash(row["senha"], senha):
            return None
        return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}

    def create(self, nome, email, senha, tipo=TIPO_USUARIO_PADRAO):
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, generate_password_hash(senha), tipo),
            )
        return cursor.lastrowid

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
