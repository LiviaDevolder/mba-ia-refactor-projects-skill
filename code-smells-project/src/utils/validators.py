"""Validação de entrada centralizada (create e update usam as mesmas regras)."""
import math
import re

from src.utils.constants import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    NOME_PRODUTO_MAX,
    NOME_PRODUTO_MIN,
    SQLITE_INT_MAX,
    STATUS_PEDIDO_VALIDOS,
)
from src.utils.errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _as_finite_float(value):
    """float finito, ou None para não numéricos, NaN, Infinity e valores grandes demais."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _is_int(value):
    """Inteiro que cabe na coluna INTEGER (64 bits) do SQLite."""
    return isinstance(value, int) and not isinstance(value, bool) and abs(value) <= SQLITE_INT_MAX


def _as_id(value):
    """Aceita inteiro ou string numérica (o contrato original aceitava ambos)."""
    if _is_int(value):
        return value
    if isinstance(value, str) and value.strip().isdecimal():
        number = int(value.strip()) if len(value.strip()) <= 19 else None
        return number if _is_int(number) else None
    return None


def require_json(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload


def validate_produto(payload):
    """Valida o payload de criação/atualização de produto e devolve os campos normalizados."""
    dados = require_json(payload)
    if "nome" not in dados:
        raise ValidationError("Nome é obrigatório")
    if "preco" not in dados:
        raise ValidationError("Preço é obrigatório")
    if "estoque" not in dados:
        raise ValidationError("Estoque é obrigatório")

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = _as_finite_float(dados["preco"])
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome inválido")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição inválida")
    if preco is None:
        raise ValidationError("Preço inválido")
    if not _is_int(estoque):
        raise ValidationError("Estoque inválido")

    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def parse_preco_filtro(value):
    """Converte filtro de preço da query string; vazio/ausente vira None."""
    if not value:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValidationError("Filtro de preço inválido")


def validate_novo_usuario(payload):
    dados = require_json(payload)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")
    if not _EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    return {"nome": nome, "email": email, "senha": senha}


def validate_login(payload):
    dados = payload if isinstance(payload, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    if not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email, senha


def validate_novo_pedido(payload):
    dados = require_json(payload)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    usuario_id = _as_id(usuario_id)
    if usuario_id is None:
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens do pedido inválidos")

    normalizados = []
    for item in itens:
        if not isinstance(item, dict):
            raise ValidationError("Item do pedido inválido")
        produto_id = _as_id(item.get("produto_id"))
        quantidade = item.get("quantidade")
        if produto_id is None or not _is_int(quantidade) or quantidade <= 0:
            raise ValidationError("Item do pedido inválido: informe produto_id e quantidade (> 0)")
        normalizados.append({"produto_id": produto_id, "quantidade": quantidade})
    return usuario_id, normalizados


def validate_status_pedido(payload):
    dados = payload if isinstance(payload, dict) else {}
    novo_status = dados.get("status", "")
    if novo_status not in STATUS_PEDIDO_VALIDOS:
        raise ValidationError("Status inválido")
    return novo_status
