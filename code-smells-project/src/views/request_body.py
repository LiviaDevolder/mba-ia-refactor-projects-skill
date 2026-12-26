from flask import request

from src.utils.errors import ValidationError


def ler_json():
    try:
        return request.get_json()
    except RecursionError:  # JSON aninhado demais
        raise ValidationError("JSON inválido")
