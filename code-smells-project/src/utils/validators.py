"""Validação de entrada, compartilhada por todos os casos de uso."""
import math

from src.utils import constants as c
from src.utils.errors import ValidationError


def require_object(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload


CAMPOS_FEMININOS = ("Senha", "Descrição")


def texto(valor, campo, maximo):
    if not isinstance(valor, str):
        raise ValidationError(f"{campo} deve ser um texto")
    try:
        valor.encode("utf-8")
    except UnicodeEncodeError:
        raise ValidationError(f"{campo} contém caracteres inválidos")
    if len(valor) > maximo:
        raise ValidationError(f"{campo} muito {'longa' if campo in CAMPOS_FEMININOS else 'longo'}")
    return valor


def inteiro(valor, campo, minimo, maximo):
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValidationError(f"{campo} deve ser um número inteiro")
    if not minimo <= valor <= maximo:
        raise ValidationError(f"{campo} deve estar entre {minimo} e {maximo}")
    return valor


def normalizar_email(email):
    return email.strip().lower() if isinstance(email, str) else email


def _valor_nao_negativo(valor, campo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValidationError(f"{campo} deve ser um número")
    if isinstance(valor, float) and not math.isfinite(valor):
        raise ValidationError(f"{campo} inválido")
    if valor < 0:
        raise ValidationError(f"{campo} não pode ser negativo")
    if valor > maximo:
        raise ValidationError(f"{campo} acima do máximo permitido ({maximo})")
    return valor


def validar_produto(payload):
    dados = require_object(payload)
    for chave, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if chave not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")

    nome = texto(dados["nome"], "Nome", c.NOME_MAX)
    if len(nome.strip()) < c.NOME_MIN:
        raise ValidationError("Nome muito curto")
    preco = _valor_nao_negativo(dados["preco"], "Preço", c.PRECO_MAX)
    estoque = _valor_nao_negativo(dados["estoque"], "Estoque", c.ESTOQUE_MAX)
    categoria = dados.get("categoria", c.CATEGORIA_PADRAO)
    if categoria not in c.CATEGORIAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(c.CATEGORIAS)))

    return {
        "nome": nome,
        "descricao": texto(dados.get("descricao", ""), "Descrição", c.DESCRICAO_MAX),
        "preco": preco,
        "estoque": inteiro(estoque, "Estoque", 0, c.ESTOQUE_MAX),
        "categoria": categoria,
    }


def validar_filtro_preco(valor, campo):
    if not valor:
        return None
    try:
        numero = float(valor)
    except ValueError:
        raise ValidationError(f"{campo} deve ser um número")
    return _valor_nao_negativo(numero, campo, c.PRECO_MAX)


def validar_pedido(payload):
    dados = require_object(payload)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if usuario_id is None or usuario_id == "":
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens deve ser uma lista")
    if len(itens) > c.ITENS_MAX:
        raise ValidationError(f"Pedido aceita no máximo {c.ITENS_MAX} itens")

    validados = []
    for item in itens:
        if not isinstance(item, dict):
            raise ValidationError("Item inválido")
        validados.append({
            "produto_id": inteiro(item.get("produto_id"), "Produto ID", 1, c.ID_MAX),
            "quantidade": inteiro(item.get("quantidade"), "Quantidade", 1, c.QUANTIDADE_MAX),
        })
    return inteiro(usuario_id, "Usuario ID", 1, c.ID_MAX), validados
