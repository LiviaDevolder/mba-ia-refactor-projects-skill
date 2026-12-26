"""Conexão por request, schema, migração de bancos antigos e seed."""
import re
import sqlite3
from contextlib import contextmanager

from flask import g
from werkzeug.security import generate_password_hash

from src.utils.validators import normalizar_email

# Formato exato gerado pelo Werkzeug: o que não casar é tratado como texto puro.
HASH_WERKZEUG = re.compile(
    r"(scrypt:\d+:\d+:\d+\$[A-Za-z0-9]{16}\$[0-9a-f]{128}|pbkdf2:sha(256|512):\d+\$[A-Za-z0-9]{16}\$[0-9a-f]{64,128})"
)

TABELAS = {
    "produtos": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,
    "usuarios": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,
    "pedidos": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER REFERENCES usuarios(id),
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,
    "itens_pedido": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER REFERENCES pedidos(id),
        produto_id INTEGER REFERENCES produtos(id),
        quantidade INTEGER,
        preco_unitario REAL
    """,
}
TABELAS_COM_FK = ("pedidos", "itens_pedido")

PRODUTOS_EXEMPLO = (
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

# Credenciais de demonstração: só são criadas com SEED_DATABASE=true.
USUARIOS_EXEMPLO = (
    ("Admin", "admin@loja.com", "admin123", "admin"),  # scan-ok: senha de exemplo do seed, gravada como hash e desligada por padrão
    ("João Silva", "joao@email.com", "123456", "cliente"),  # scan-ok: senha de exemplo do seed
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),  # scan-ok: senha de exemplo do seed
)


def connect(path):
    # isolation_level=None: transações são explícitas (ver transaction()).
    conexao = sqlite3.connect(path, isolation_level=None, timeout=10)
    conexao.row_factory = sqlite3.Row
    conexao.create_function("normalizar_email", 1, normalizar_email, deterministic=True)
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")


class Database:
    def __init__(self, path):
        self.path = path

    def connection(self):
        if "db" not in g:
            g.db = connect(self.path)
        return g.db

    def close(self, _erro=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def initialize(self, seed_usuarios):
        db = connect(self.path)
        try:
            with transaction(db):
                for nome, colunas in TABELAS.items():
                    db.execute(f"CREATE TABLE IF NOT EXISTS {nome} ({colunas})")
            _adicionar_chaves_estrangeiras(db)
            db.execute("PRAGMA secure_delete = ON")  # sobrescreve o texto puro substituído
            with transaction(db):
                convertidas = _converter_senhas_em_texto_puro(db)
                _semear(db, seed_usuarios)
            if convertidas:
                db.execute("VACUUM")  # elimina cópias antigas que restaram em páginas livres
        finally:
            db.close()


def _adicionar_chaves_estrangeiras(db):
    """Bancos criados pela versão anterior não têm FK: recria as tabelas preservando os dados."""
    pendentes = [t for t in TABELAS_COM_FK if not db.execute(f"PRAGMA foreign_key_list({t})").fetchall()]
    if not pendentes:
        return
    db.execute("PRAGMA foreign_keys = OFF")  # linhas órfãs antigas são mantidas como histórico
    with transaction(db):
        for tabela in pendentes:
            # O DROP apaga a sequência; sem restaurá-la, ids já usados (com itens órfãos) voltariam.
            sequencia = db.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", (tabela,)).fetchone()
            db.execute(f"CREATE TABLE {tabela}_nova ({TABELAS[tabela]})")
            db.execute(f"INSERT INTO {tabela}_nova SELECT * FROM {tabela}")  # scan-ok: nomes de tabela são constantes internas (TABELAS_COM_FK)
            db.execute(f"DROP TABLE {tabela}")
            db.execute(f"ALTER TABLE {tabela}_nova RENAME TO {tabela}")
            if sequencia:
                db.execute("DELETE FROM sqlite_sequence WHERE name = ?", (tabela,))
                db.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (tabela, sequencia["seq"]))
    db.execute("PRAGMA foreign_keys = ON")


def _converter_senhas_em_texto_puro(db):
    convertidas = 0
    for linha in db.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL").fetchall():
        senha = str(linha["senha"])
        if not HASH_WERKZEUG.fullmatch(senha):
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (generate_password_hash(senha), linha["id"]))
            convertidas += 1
    return convertidas


def _semear(db, seed_usuarios):
    if db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_EXEMPLO,
        )
    if seed_usuarios and db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            [(n, e, generate_password_hash(s), t) for n, e, s, t in USUARIOS_EXEMPLO],
        )
