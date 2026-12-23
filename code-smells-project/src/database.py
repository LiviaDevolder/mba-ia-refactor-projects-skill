"""Conexão SQLite por request, transação, schema, migração de senhas e dados de exemplo."""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g
from werkzeug.security import generate_password_hash

from src.utils.constants import TIPO_ADMIN, TIPO_CLIENTE
from src.utils.validators import normalizar_email

# Gravada em PRAGMA user_version; bancos criados antes da refatoração têm 0.
VERSAO_DO_SCHEMA = 1

TABELAS = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT UNIQUE,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER REFERENCES usuarios (id),
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER REFERENCES pedidos (id),
        produto_id INTEGER REFERENCES produtos (id),
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

PRODUTOS_DE_EXEMPLO = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Contas de desenvolvimento, criadas só com SEED_DATABASE=true.
USUARIOS_DE_EXEMPLO = (
    ("Admin", "admin@loja.com", "admin123", TIPO_ADMIN),
    ("João Silva", "joao@email.com", "123456", TIPO_CLIENTE),
    ("Maria Santos", "maria@email.com", "senha123", TIPO_CLIENTE),
)


def conectar(caminho):
    # isolation_level=None: cada comando confirma sozinho; escrita multi-etapa usa transacao().
    conexao = sqlite3.connect(caminho, isolation_level=None)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


@contextmanager
def transacao(conexao):
    """Reserva a escrita desde o início, confirma no sucesso e desfaz em qualquer exceção."""
    conexao.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conexao.execute("ROLLBACK")
        raise
    conexao.execute("COMMIT")


def get_db():
    if "db" not in g:
        g.db = conectar(current_app.config["SETTINGS"].DATABASE_PATH)
    return g.db


def fechar_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def inicializar_banco(settings):
    conexao = conectar(settings.DATABASE_PATH)
    try:
        with transacao(conexao):
            for tabela in TABELAS:
                conexao.execute(tabela)
            senhas_migradas = _migrar_usuarios_legados(conexao)
            if settings.SEED_DATABASE:
                _inserir_exemplos(conexao)
        if senhas_migradas:
            conexao.execute("VACUUM")  # remove do arquivo as páginas livres com senhas antigas
    finally:
        conexao.close()


def _migrar_usuarios_legados(conexao):
    """Converte senhas em texto puro para hash, uma única vez por banco."""
    if conexao.execute("PRAGMA user_version").fetchone()[0] >= VERSAO_DO_SCHEMA:
        return 0
    usuarios = conexao.execute(
        "SELECT id, email, senha FROM usuarios WHERE email IS NOT NULL AND senha IS NOT NULL"
    ).fetchall()
    conexao.executemany(
        "UPDATE usuarios SET email = ?, senha = ? WHERE id = ?",
        [
            (normalizar_email(usuario["email"]), generate_password_hash(usuario["senha"]), usuario["id"])
            for usuario in usuarios
        ],
    )
    conexao.execute(f"PRAGMA user_version = {VERSAO_DO_SCHEMA}")
    return len(usuarios)


def _inserir_exemplos(conexao):
    if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
        conexao.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_DE_EXEMPLO,
        )
    if conexao.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        conexao.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            [
                (nome, email, generate_password_hash(senha), tipo)
                for nome, email, senha, tipo in USUARIOS_DE_EXEMPLO
            ],
        )
