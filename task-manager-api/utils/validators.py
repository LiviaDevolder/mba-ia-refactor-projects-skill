"""Validação de entrada compartilhada por create e update."""
import re
from datetime import datetime

from utils.constants import (
    DATE_FORMAT, MAX_DB_INT, MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH,
    MIN_PRIORITY, MIN_TITLE_LENGTH, VALID_ROLES, VALID_STATUSES,
)
from utils.errors import ValidationError

EMAIL_RE = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def require_json(payload, allow_empty=False):
    if not isinstance(payload, dict) or (not payload and not allow_empty):
        raise ValidationError("Dados inválidos")
    return payload


def parse_id(value):
    """Inteiro positivo que cabe numa coluna SQLite, ou None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and value.isdigit():
        value = int(value)
    if isinstance(value, int) and 0 < value <= MAX_DB_INT:
        return value
    return None


def parse_query_int(value, message):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(message)
    if abs(number) > MAX_DB_INT:
        raise ValidationError(message)
    return number


def optional_text(value, message):
    if value is not None and not isinstance(value, str):
        raise ValidationError(message)
    return value


def validate_title(value, required):
    if required and not value:
        raise ValidationError("Título é obrigatório")
    if not isinstance(value, str):
        raise ValidationError("Título inválido")
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError("Título muito curto")
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError("Título muito longo")
    return value


def validate_status(value):
    if not isinstance(value, str) or value not in VALID_STATUSES:
        raise ValidationError("Status inválido")
    return value


def validate_priority(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("Prioridade inválida")
    if not MIN_PRIORITY <= value <= MAX_PRIORITY:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return value


def validate_due_date(value, message):
    if not value:
        return None
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message)


def validate_tags(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return ",".join(value)
    raise ValidationError("Tags inválidas")


def validate_email(value):
    value = value.strip().lower() if isinstance(value, str) else value
    if not isinstance(value, str) or not EMAIL_RE.match(value):
        raise ValidationError("Email inválido")
    return value


def validate_password(value, message):
    if not isinstance(value, str):
        raise ValidationError("Senha inválida")
    if len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return value


def validate_role(value):
    if not isinstance(value, str) or value not in VALID_ROLES:
        raise ValidationError("Role inválido")
    return value


def validate_name(value):
    if not value:
        raise ValidationError("Nome é obrigatório")
    if not isinstance(value, str):
        raise ValidationError("Nome inválido")
    return value


def validate_color(value):
    if not isinstance(value, str) or not COLOR_RE.match(value):
        raise ValidationError("Cor inválida")
    return value


def validate_bool(value, message):
    if not isinstance(value, bool):
        raise ValidationError(message)
    return value
