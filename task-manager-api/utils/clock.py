from datetime import datetime, timezone


def utcnow():
    """UTC sem tzinfo, compatível com as colunas DateTime já gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def percentage(part, total):
    return round((part / total) * 100, 2) if total else 0
