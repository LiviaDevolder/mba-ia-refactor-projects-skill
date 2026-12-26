"""Validadores usados por criação e atualização. Todos lançam ValidationError."""
import re
from datetime import datetime

from src.utils import constants as c
from src.utils.errors import ValidationError

EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+')
INTEGER_PATTERN = re.compile(r'-?[0-9]{1,19}')
INVALID_DATA = 'Dados inválidos'


def require_object(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError(INVALID_DATA)
    return payload


def require_dict(payload):
    if not isinstance(payload, dict):
        raise ValidationError(INVALID_DATA)
    return payload


def text(value, max_length, message=INVALID_DATA):
    """Texto puro, dentro do limite e sem caracteres que não podem ser gravados."""
    if not isinstance(value, str) or len(value) > max_length:
        raise ValidationError(message)
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        raise ValidationError(message)
    return value


def optional_text(value, max_length):
    return None if value is None else text(value, max_length)


def title(value):
    if not value:
        raise ValidationError('Título é obrigatório')
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < c.MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > c.MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return text(value, c.MAX_TITLE_LENGTH)


def status(value):
    if value not in c.STATUSES:
        raise ValidationError('Status inválido')
    return value


def priority(value):
    if isinstance(value, bool) or not isinstance(value, int) \
            or not c.MIN_PRIORITY <= value <= c.MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {c.MIN_PRIORITY} e {c.MAX_PRIORITY}')
    return value


def reference_id(value):
    """Id opcional vindo do corpo: None/"" = sem referência; o resto precisa existir no banco."""
    if value is None or value == '':
        return None
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValidationError(INVALID_DATA)
    if isinstance(value, str):
        # Texto não numérico nunca existe no banco: vira 0 e resulta em "não encontrado".
        return int(value) if INTEGER_PATTERN.fullmatch(value) else 0
    return value


def integer_param(value, message):
    if not INTEGER_PATTERN.fullmatch(value) or abs(int(value)) > c.MAX_DB_INT:
        raise ValidationError(message)
    return int(value)


def due_date(value, message):
    if not value:
        return None
    try:
        return datetime.strptime(value, c.DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(message)


def tags(value):
    if value is None:
        return None
    if isinstance(value, list):
        if not all(isinstance(item, str) for item in value):
            raise ValidationError('Tags inválidas')
        value = ','.join(value)
    return text(value, c.MAX_TAGS_LENGTH, 'Tags inválidas')


def normalize_email(value):
    return value.strip().lower()


def email(value):
    value = normalize_email(text(value, c.MAX_EMAIL_LENGTH, 'Email inválido'))
    if not EMAIL_PATTERN.fullmatch(value):
        raise ValidationError('Email inválido')
    return value


def password(value, short_message):
    value = text(value, c.MAX_PASSWORD_LENGTH, 'Senha inválida')
    if len(value) < c.MIN_PASSWORD_LENGTH:
        raise ValidationError(short_message)
    return value


def role(value):
    if value not in c.ROLES:
        raise ValidationError('Role inválido')
    return value


def active(value):
    if value not in (True, False) or not isinstance(value, int):
        raise ValidationError(INVALID_DATA)
    return bool(value)


def user_name(value):
    if not value:
        raise ValidationError('Nome é obrigatório')
    return text(value, c.MAX_USER_NAME_LENGTH, 'Nome inválido')


def category_name(value):
    if not value:
        raise ValidationError('Nome é obrigatório')
    return text(value, c.MAX_CATEGORY_NAME_LENGTH, 'Nome inválido')


def color(value):
    return optional_text(value, c.MAX_COLOR_LENGTH)
