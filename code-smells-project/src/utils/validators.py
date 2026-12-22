"""Validação centralizada de payloads (usada por create e update)."""
import math
import re

from src.utils.constants import (
    CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN,
    SQLITE_MAX_INT, STATUS_PEDIDO_VALIDOS,
)
from src.utils.errors import NotFoundError, ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def as_dict(payload):
    """Body JSON como dict ({} quando ausente/inválido)."""
    return payload if isinstance(payload, dict) else {}


def require_payload(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload


def path_id(value, message):
    """Id da URL: fora do intervalo da coluna => recurso inexistente."""
    if value > SQLITE_MAX_INT:
        raise NotFoundError(message)
    return value


def _int(value, message, minimum=None):
    if isinstance(value, bool) or not isinstance(value, int) or abs(value) > SQLITE_MAX_INT:
        raise ValidationError(message)
    if minimum is not None and value < minimum:
        raise ValidationError(message)
    return value


def _number(value, message):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(message)
    return value


def _text(value, message):
    if not isinstance(value, str):
        raise ValidationError(message)
    return value


def validate_produto(payload):
    dados = require_payload(payload)
    if "nome" not in dados:
        raise ValidationError("Nome é obrigatório")
    if "preco" not in dados:
        raise ValidationError("Preço é obrigatório")
    if "estoque" not in dados:
        raise ValidationError("Estoque é obrigatório")

    nome = _text(dados["nome"], "Nome inválido")
    descricao = _text(dados.get("descricao", ""), "Descrição inválida")
    preco = _number(dados["preco"], "Preço inválido")
    estoque = _int(dados["estoque"], "Estoque inválido")
    categoria = _text(dados.get("categoria", CATEGORIA_PADRAO), "Categoria inválida")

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
    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def validate_busca(args):
    def preco(name):
        raw = args.get(name)
        if not raw:
            return None
        try:
            value = float(raw)
        except ValueError:
            raise ValidationError("Parâmetro " + name + " inválido")
        if not math.isfinite(value):
            raise ValidationError("Parâmetro " + name + " inválido")
        return value

    return {
        "termo": args.get("q", ""),
        "categoria": args.get("categoria") or None,
        "preco_min": preco("preco_min"),
        "preco_max": preco("preco_max"),
    }


def validate_usuario(payload):
    dados = require_payload(payload)
    nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    nome = _text(nome, "Nome inválido")
    email = _text(email, "Email inválido").strip()
    senha = _text(senha, "Senha inválida")
    if not EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    return {"nome": nome, "email": email, "senha": senha}


def validate_login(payload):
    dados = as_dict(payload)
    email, senha = dados.get("email", ""), dados.get("senha", "")
    if not email or not senha or not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email.strip(), senha


def validate_pedido(payload):
    dados = require_payload(payload)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    usuario_id = _int(usuario_id, "Usuario ID inválido", minimum=1)
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    validos = []
    for item in itens:
        if not isinstance(item, dict):
            raise ValidationError("Item inválido")
        produto_id = _int(item.get("produto_id"), "Produto inválido no item", minimum=1)
        quantidade = _int(item.get("quantidade"), "Quantidade deve ser um inteiro maior que zero", minimum=1)
        validos.append({"produto_id": produto_id, "quantidade": quantidade})
    return usuario_id, validos


def validate_status(payload):
    status = as_dict(payload).get("status", "")
    if status not in STATUS_PEDIDO_VALIDOS:
        raise ValidationError("Status inválido")
    return status
