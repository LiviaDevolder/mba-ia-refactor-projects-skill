"""Dados de exemplo (mesmas credenciais do projeto original, gravadas com hash)."""
from werkzeug.security import generate_password_hash

PRODUTOS = [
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
]

# Senhas de exemplo de desenvolvimento, documentadas no README.
USUARIOS = [
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def seed(database):
    """Popula o banco vazio e converte senhas legadas em texto puro para hash."""
    with database.standalone() as conn:
        if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                PRODUTOS,
            )
            conn.executemany(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                [(nome, email, generate_password_hash(senha), tipo) for nome, email, senha, tipo in USUARIOS],
            )
        legados = conn.execute("SELECT id, senha FROM usuarios").fetchall()
        for row in legados:
            if row["senha"] and not row["senha"].startswith(HASH_PREFIXES):
                conn.execute("UPDATE usuarios SET senha = ? WHERE id = ?",
                             (generate_password_hash(row["senha"]), row["id"]))
