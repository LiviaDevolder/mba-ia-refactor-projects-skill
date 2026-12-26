from flask import request

from src.utils.errors import ValidationError


def read_json():
    """Único ponto que lê o corpo das requisições."""
    try:
        return request.get_json()
    except RecursionError:  # JSON aninhado demais estoura o parser
        raise ValidationError('JSON inválido')
