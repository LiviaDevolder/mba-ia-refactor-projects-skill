"""Validação de entrada. Recebe dados crus do cliente e lança ValidationError."""
import re
from datetime import datetime

from utils.constants import (
    DATE_FORMAT, DEFAULT_COLOR, DEFAULT_PRIORITY, DEFAULT_ROLE, MAX_CATEGORY_DESCRIPTION_LENGTH,
    MAX_EMAIL_LENGTH, MAX_INTEGER, MAX_NAME_LENGTH, MAX_PRIORITY, MAX_TAGS_LENGTH,
    MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, STATUS_PENDING,
    VALID_ROLES, VALID_STATUSES,
)
from utils.errors import ValidationError

EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+')
COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')
INTEGER_PATTERN = re.compile(r'-?[0-9]{1,19}')


def require_object(payload, allow_empty=False):
    if not isinstance(payload, dict) or not (payload or allow_empty):
        raise ValidationError('Dados inválidos')
    return payload


def validate_task(payload, partial=False):
    """Valida o body de create (partial=False) e de update (partial=True) de task."""
    require_object(payload)
    if not partial:
        if not payload.get('title'):
            raise ValidationError('Título é obrigatório')
        payload = {
            'description': '', 'status': STATUS_PENDING, 'priority': DEFAULT_PRIORITY,
            'user_id': None, 'category_id': None, **payload,
        }

    data = {}
    if 'title' in payload:
        data['title'] = _task_title(payload['title'])
    if 'description' in payload:
        data['description'] = _optional_text(payload['description'], 'Descrição inválida')
    if 'status' in payload:
        if payload['status'] not in VALID_STATUSES:
            raise ValidationError('Status inválido')
        data['status'] = payload['status']
    if 'priority' in payload:
        data['priority'] = _priority(payload['priority'])
    if 'user_id' in payload:
        data['user_id'] = _reference_id(payload['user_id'], 'user_id inválido')
    if 'category_id' in payload:
        data['category_id'] = _reference_id(payload['category_id'], 'category_id inválido')
    if 'due_date' in payload:
        message = 'Formato de data inválido' if partial else 'Formato de data inválido. Use YYYY-MM-DD'
        data['due_date'] = _date(payload['due_date'], message)
    if 'tags' in payload:
        data['tags'] = _tags(payload['tags'])
    return data


def validate_new_user(payload):
    require_object(payload)
    for field, message in (('name', 'Nome é obrigatório'), ('email', 'Email é obrigatório'),
                           ('password', 'Senha é obrigatória')):
        if not payload.get(field):
            raise ValidationError(message)
    return {
        'name': _name(payload['name']),
        'email': _email(payload['email']),
        'password': _password(payload['password'], 'Senha deve ter no mínimo 4 caracteres'),
        'role': _role(payload.get('role', DEFAULT_ROLE)),
    }


def validate_user_changes(payload):
    require_object(payload)
    data = {}
    if 'name' in payload:
        data['name'] = _name(payload['name'])
    if 'email' in payload:
        data['email'] = _email(payload['email'])
    if 'password' in payload:
        data['password'] = _password(payload['password'], 'Senha muito curta')
    if 'role' in payload:
        data['role'] = _role(payload['role'])
    if 'active' in payload:
        if payload['active'] not in (True, False):
            raise ValidationError('Campo active inválido')
        data['active'] = bool(payload['active'])
    return data


def validate_credentials(payload):
    require_object(payload)
    email, password = payload.get('email'), payload.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    return normalize_email(_text(email, 'Email inválido')), _text(password, 'Senha inválida')


def validate_category(payload, partial=False):
    require_object(payload, allow_empty=partial)
    if not partial:
        payload = {'name': None, 'description': '', 'color': DEFAULT_COLOR, **payload}

    data = {}
    if 'name' in payload:
        data['name'] = _name(payload['name'])
    if 'description' in payload:
        data['description'] = _optional_text(
            payload['description'], 'Descrição inválida', MAX_CATEGORY_DESCRIPTION_LENGTH)
    if 'color' in payload:
        color = payload['color']
        if not isinstance(color, str) or not COLOR_PATTERN.fullmatch(color):
            raise ValidationError('Cor inválida. Use #RRGGBB')
        data['color'] = color
    return data


def parse_query_integer(value, message):
    """Inteiro vindo da query string; vazio significa filtro não informado."""
    return _integer(value, message) if value else None


def normalize_email(email):
    return email.strip().lower()


def _text(value, message, max_length=None):
    if not isinstance(value, str) or (max_length and len(value) > max_length):
        raise ValidationError(message)
    try:
        value.encode('utf-8')  # surrogates soltos não podem ser gravados no banco
    except UnicodeEncodeError:
        raise ValidationError(message) from None
    return value


def _optional_text(value, message, max_length=None):
    return None if value is None else _text(value, message, max_length)


def _integer(value, message):
    if isinstance(value, str) and INTEGER_PATTERN.fullmatch(value):
        value = int(value)
    if type(value) is not int or abs(value) > MAX_INTEGER:  # type() exclui bool
        raise ValidationError(message)
    return value


def _reference_id(value, message):
    return None if value is None else _integer(value, message)


def _task_title(value):
    title = _text(value, 'Título inválido')
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _priority(value):
    priority = _integer(value, 'Prioridade inválida')
    if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return priority


def _date(value, message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(message) from None


def _tags(value):
    if isinstance(value, list):
        value = ','.join(_text(tag, 'Tags inválidas') for tag in value)
    return _optional_text(value, 'Tags inválidas', MAX_TAGS_LENGTH)


def _name(value):
    if not value:
        raise ValidationError('Nome é obrigatório')
    return _text(value, 'Nome inválido', MAX_NAME_LENGTH)


def _email(value):
    email = normalize_email(_text(value, 'Email inválido'))
    if len(email) > MAX_EMAIL_LENGTH or not EMAIL_PATTERN.fullmatch(email):
        raise ValidationError('Email inválido')
    return email


def _password(value, short_message):
    password = _text(value, 'Senha inválida')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(short_message)
    return password


def _role(value):
    if value not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return value
