"""Acesso a dados de usuários. A senha só circula como hash e nunca é serializada."""
from werkzeug.security import check_password_hash, generate_password_hash


class UsuarioModel:
    CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")

    def __init__(self, conexao):
        self._conexao = conexao

    def listar(self):
        linhas = self._conexao.execute("SELECT * FROM usuarios ORDER BY id").fetchall()
        return [self._serializar(linha) for linha in linhas]

    def buscar_por_id(self, usuario_id):
        linha = self._conexao.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return self._serializar(linha) if linha else None

    def email_existe(self, email):
        return self._buscar_por_email(email) is not None

    def autenticar(self, email, senha):
        """Devolve o usuário se a senha confere, senão None."""
        linha = self._buscar_por_email(email)
        if linha is None or not linha["senha"] or not check_password_hash(linha["senha"], senha):
            return None
        return self._serializar(linha)

    def criar(self, nome, email, senha_hash):
        return self._conexao.execute(
            "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash)
        ).lastrowid

    @staticmethod
    def gerar_hash(senha):
        return generate_password_hash(senha)

    def _buscar_por_email(self, email):
        return self._conexao.execute(
            "SELECT * FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchone()

    def _serializar(self, linha):
        return {campo: linha[campo] for campo in self.CAMPOS_PUBLICOS}
