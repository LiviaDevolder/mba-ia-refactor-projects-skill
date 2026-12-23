from datetime import datetime, timezone


def utcnow():
    """UTC sem fuso, compatível com as colunas DateTime existentes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)
