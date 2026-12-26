import math


def finito(valor, casas=None):
    """Impede Infinity/NaN em respostas (ex.: soma de dados antigos enormes)."""
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    return round(valor, casas) if casas is not None else valor
