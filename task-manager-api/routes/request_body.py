from flask import request

from utils.errors import ValidationError


def read_json():
    """Único ponto que lê o corpo: JSON aninhado demais vira 400, não 500."""
    try:
        return request.get_json()
    except RecursionError:
        raise ValidationError('JSON inválido')
