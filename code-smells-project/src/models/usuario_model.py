"""Acesso a dados de usuários. A senha nunca sai deste módulo."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import TIPO_CLIENTE


def usuario_to_dict(row):
    return {"id": row["id"], "nome": row["nome"], "email": row["email"],
            "tipo": row["tipo"], "criado_em": row["criado_em"]}


class UsuarioModel:
    def __init__(self, database):
        self.database = database

    def list_all(self):
        rows = self.database.get().execute("SELECT * FROM usuarios").fetchall()
        return [usuario_to_dict(row) for row in rows]

    def find_by_id(self, usuario_id):
        row = self.database.get().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return usuario_to_dict(row) if row else None

    def email_exists(self, email):
        row = self.database.get().execute(
            "SELECT 1 FROM usuarios WHERE lower(email) = lower(?)", (email,)
        ).fetchone()
        return row is not None

    def authenticate(self, email, senha):
        """Busca por e-mail (parametrizado) e confere o hash em código."""
        row = self.database.get().execute(
            "SELECT * FROM usuarios WHERE lower(email) = lower(?)", (email,)
        ).fetchone()
        if row and row["senha"] and check_password_hash(row["senha"], senha):
            return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
        return None

    def create(self, nome, email, senha, tipo=TIPO_CLIENTE):
        with self.database.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, generate_password_hash(senha), tipo),
            )
            return cursor.lastrowid
