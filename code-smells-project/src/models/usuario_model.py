"""Acesso a dados de usuários. Senhas só como hash e nunca serializadas."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.utils.constants import TIPO_USUARIO_PADRAO


def to_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def to_login_dict(row):
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def listar(db):
    return [to_dict(row) for row in db.execute("SELECT * FROM usuarios").fetchall()]


def buscar_por_id(db, usuario_id):
    row = db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return to_dict(row) if row else None


def criar(db, nome, email, senha, tipo=TIPO_USUARIO_PADRAO):
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def autenticar(db, email, senha):
    """Retorna o usuário (sem senha) se as credenciais conferirem, senão None."""
    rows = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchall()
    for row in rows:
        if row["senha"] and check_password_hash(row["senha"], senha):
            return to_login_dict(row)
    return None
