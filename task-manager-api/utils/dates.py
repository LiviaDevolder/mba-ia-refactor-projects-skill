from datetime import datetime, timezone


def utcnow():
    """UTC "naive", compatível com as colunas DateTime existentes (substitui datetime.utcnow)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(value):
    return str(value) if value else None
