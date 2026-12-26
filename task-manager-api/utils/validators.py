"""Validação de tipo, limites e formato das entradas do cliente."""
import re
from datetime import datetime

from utils import constants as const
from utils.errors import ValidationError

EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+')
COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')
INVALID_DATA = 'Dados inválidos'


def require_object(payload, allow_empty=False):
    if not isinstance(payload, dict) or (not payload and not allow_empty):
        raise ValidationError(INVALID_DATA)
    return payload


def text(value, message, max_length=None):
    """Texto UTF-8 válido, sem NUL e dentro do limite."""
    if not isinstance(value, str) or '\x00' in value or (max_length and len(value) > max_length):
        raise ValidationError(message)
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        raise ValidationError(message)
    return value


def title(value):
    value = text(value, 'Título inválido')
    if len(value) < const.MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > const.MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def description(value, max_length=const.MAX_DESCRIPTION_LENGTH):
    if value is None:
        return None
    return text(value, 'Descrição inválida', max_length)


def status(value):
    if value not in const.VALID_STATUSES:
        raise ValidationError('Status inválido')
    return value


def priority(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError('Prioridade inválida')
    if not const.MIN_PRIORITY <= value <= const.MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return value


def integer(value, message):
    """Inteiro (ou texto numérico) que cabe na coluna."""
    if isinstance(value, str):
        try:
            value = int(value)
        except ValueError:
            raise ValidationError(message)
    if not isinstance(value, int) or isinstance(value, bool) or abs(value) > const.MAX_DB_INTEGER:
        raise ValidationError(message)
    return value


def optional_reference(value, message):
    if value is None or value == '':
        return None
    return integer(value, message)


def due_date(value, message):
    if not value:
        return None
    try:
        return datetime.strptime(value, const.DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(message)


def tags(value):
    if not value:
        return None
    if isinstance(value, list):
        value = ','.join(text(item, 'Tags inválidas') for item in value)
    return text(value, 'Tags inválidas', const.MAX_TAGS_LENGTH)


def name(value):
    value = text(value, 'Nome inválido', const.MAX_NAME_LENGTH)
    if not value.strip():
        raise ValidationError('Nome é obrigatório')
    return value


def normalize_email(value):
    return value.strip().lower()


def email(value):
    value = normalize_email(text(value, 'Email inválido'))
    if len(value) > const.MAX_EMAIL_LENGTH or not EMAIL_PATTERN.fullmatch(value):
        raise ValidationError('Email inválido')
    return value


def new_password(value, short_message):
    value = text(value, 'Senha inválida')
    if len(value) < const.MIN_PASSWORD_LENGTH:
        raise ValidationError(short_message)
    if len(value) > const.MAX_PASSWORD_LENGTH:
        raise ValidationError('Senha muito longa')
    return value


def role(value):
    if value not in const.VALID_ROLES:
        raise ValidationError('Role inválido')
    return value


def active(value):
    if not isinstance(value, bool):
        raise ValidationError('Campo active deve ser booleano')
    return value


def color(value):
    value = text(value, 'Cor inválida')
    if not COLOR_PATTERN.fullmatch(value):
        raise ValidationError('Cor inválida')
    return value
