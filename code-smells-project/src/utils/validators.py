"""Validação de entrada, sem dependência do framework."""
import math
import re

from src.utils.constants import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    INTEIRO_MAX,
    NOME_PRODUTO_MAX,
    NOME_PRODUTO_MIN,
    STATUS_VALIDOS,
)
from src.utils.errors import NotFoundError, ValidationError

FORMATO_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def exigir_json(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload


def validar_texto(valor, campo):
    if not isinstance(valor, str):
        raise ValidationError(f"{campo} deve ser um texto")
    try:
        valor.encode("utf-8")
    except UnicodeEncodeError:
        raise ValidationError(f"{campo} contém caracteres inválidos") from None
    return valor


def validar_inteiro(valor, campo):
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValidationError(f"{campo} deve ser um número inteiro")
    if abs(valor) > INTEIRO_MAX:
        raise ValidationError(f"{campo} fora do limite permitido")
    return valor


def validar_numero(valor, campo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValidationError(f"{campo} deve ser um número")
    return _finito(valor, campo)


def validar_filtro_numerico(valor, campo):
    """Converte um parâmetro de query string; ausente ou vazio vira None."""
    if not valor:
        return None
    return _finito(valor, campo)


def _finito(valor, campo):
    try:
        numero = float(valor)
    except (ValueError, OverflowError):
        raise ValidationError(f"{campo} inválido") from None
    if not math.isfinite(numero):
        raise ValidationError(f"{campo} inválido")
    return numero


def validar_id_no_body(valor, campo):
    """Aceita inteiro ou texto numérico, como a API sempre aceitou."""
    if isinstance(valor, str) and re.fullmatch(r"[0-9]{1,19}", valor):
        valor = int(valor)
    return validar_inteiro(valor, campo)


def validar_id_na_url(valor, mensagem):
    if valor > INTEIRO_MAX:
        raise NotFoundError(mensagem)
    return valor


def validar_produto(payload):
    dados = exigir_json(payload)
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")

    nome = validar_texto(dados["nome"], "Nome")
    descricao = validar_texto(dados.get("descricao", ""), "Descrição")
    preco = validar_numero(dados["preco"], "Preço")
    estoque = validar_inteiro(dados["estoque"], "Estoque")
    categoria = validar_texto(dados.get("categoria", CATEGORIA_PADRAO), "Categoria")

    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def normalizar_email(email):
    return email.strip().lower()


def validar_cadastro(payload):
    dados = exigir_json(payload)
    nome, email, senha = (dados.get(campo, "") for campo in ("nome", "email", "senha"))
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")

    validar_texto(nome, "Nome")
    validar_texto(senha, "Senha")
    email = normalizar_email(validar_texto(email, "Email"))
    if not FORMATO_EMAIL.fullmatch(email):
        raise ValidationError("Email inválido")
    return {"nome": nome, "email": email, "senha": senha}


def validar_credenciais(payload):
    dados = exigir_json(payload)
    email, senha = dados.get("email", ""), dados.get("senha", "")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    return normalizar_email(validar_texto(email, "Email")), validar_texto(senha, "Senha")


def validar_pedido(payload):
    dados = exigir_json(payload)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens deve ser uma lista")
    return validar_id_no_body(usuario_id, "Usuario ID"), [_validar_item(item) for item in itens]


def _validar_item(item):
    if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
        raise ValidationError("Cada item deve ter produto_id e quantidade")
    quantidade = validar_inteiro(item["quantidade"], "Quantidade")
    if quantidade <= 0:
        raise ValidationError("Quantidade deve ser maior que zero")
    return {"produto_id": validar_id_no_body(item["produto_id"], "Produto ID"), "quantidade": quantidade}


def validar_status(payload):
    status = exigir_json(payload).get("status", "")
    if status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    return status
