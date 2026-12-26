VERSAO = "1.0.0"
AMBIENTE = "producao"

TIPO_CLIENTE = "cliente"
TIPO_ADMIN = "admin"
TIPOS_USUARIO = (TIPO_CLIENTE, TIPO_ADMIN)

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_PEDIDO = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)

CATEGORIA_PADRAO = "geral"
CATEGORIAS = ("informatica", "moveis", "vestuario", CATEGORIA_PADRAO, "eletronicos", "livros")

NOME_MIN = 2
NOME_MAX = 200
DESCRICAO_MAX = 2000
EMAIL_MIN = 3
EMAIL_MAX = 254
SENHA_MIN = 6
SENHA_MAX = 128
TERMO_MAX = 200
PRECO_MAX = 1_000_000
ESTOQUE_MAX = 1_000_000
QUANTIDADE_MAX = 10_000
ITENS_MAX = 100
ID_MAX = 2**63 - 1  # maior INTEGER do SQLite
CORPO_MAX_BYTES = 1024 * 1024

# (faturamento mínimo exclusivo, taxa de desconto), do maior para o menor
FAIXAS_DESCONTO = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))
