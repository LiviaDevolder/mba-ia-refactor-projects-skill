from datetime import datetime, timezone


def utcnow() -> datetime:
    """UTC atual sem tzinfo, compatível com as colunas DateTime existentes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
