from datetime import datetime, timezone


def utcnow():
    """UTC atual como datetime naive (compatível com as colunas DateTime existentes)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
