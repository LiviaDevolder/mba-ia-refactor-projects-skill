"""JSON estrito: NaN e Infinity (inclusive 1e999) em qualquer campo tornam o corpo inválido."""
import math

from flask.json.provider import DefaultJSONProvider


def _rejeitar(valor):
    raise ValueError(f"número não finito: {valor}")


def _float_finito(texto):
    numero = float(texto)
    return numero if math.isfinite(numero) else _rejeitar(texto)


class StrictJSONProvider(DefaultJSONProvider):
    def loads(self, s, **kwargs):
        return super().loads(s, parse_constant=_rejeitar, parse_float=_float_finito, **kwargs)
