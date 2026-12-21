"""Validação centralizada de entrada. Lança ValidationError com as mensagens da API."""
import re
from datetime import datetime

from utils.constants import (
    DATE_FORMAT, DEFAULT_COLOR, DEFAULT_PRIORITY, DEFAULT_ROLE, DEFAULT_STATUS, EMAIL_PATTERN,
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH,
    SQLITE_INT_MAX, VALID_ROLES, VALID_STATUSES,
)
from utils.errors import ValidationError

_EMAIL_RE = re.compile(EMAIL_PATTERN)


def require_json(payload, allow_empty=False):
    """Garante um objeto JSON; vazio só é aceito quando o endpoint original aceitava."""
    if not isinstance(payload, dict) or (not payload and not allow_empty):
        raise ValidationError('Dados inválidos')
    return payload


# ---------- tasks ----------

def validate_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def validate_status(status):
    if not isinstance(status, str) or status not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return status


def parse_int(value, message):
    if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
        raise ValidationError(message)
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValidationError(message)
    if abs(number) > SQLITE_INT_MAX:
        raise ValidationError(message)
    return number


def optional_id(value, message):
    """Referência opcional: vazio vira None; o resto precisa ser inteiro."""
    return parse_int(value, message) if value else None


def reject_nested(value, message):
    """Campos de texto não aceitam objeto nem lista."""
    if isinstance(value, (dict, list)):
        raise ValidationError(message)
    return value


def validate_active(value):
    if value not in (True, False, None):
        raise ValidationError('Campo active inválido')
    return value


def validate_priority(value):
    priority = parse_int(value, 'Prioridade inválida')
    if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return priority


def parse_due_date(value, message):
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message)


def normalize_tags(tags):
    if isinstance(tags, list):
        return ','.join(str(tag) for tag in tags)
    return reject_nested(tags, 'Tags inválidas')


def validate_task_create(payload):
    data = require_json(payload)
    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    result = {
        'title': validate_title(title),
        'description': reject_nested(data.get('description', ''), 'Descrição inválida'),
        'status': validate_status(data.get('status', DEFAULT_STATUS)),
        'priority': validate_priority(data.get('priority', DEFAULT_PRIORITY)),
        'user_id': optional_id(data.get('user_id'), 'user_id inválido'),
        'category_id': optional_id(data.get('category_id'), 'category_id inválido'),
    }
    if data.get('due_date'):
        result['due_date'] = parse_due_date(data['due_date'], 'Formato de data inválido. Use YYYY-MM-DD')
    if data.get('tags'):
        result['tags'] = normalize_tags(data['tags'])
    return result


def validate_task_update(payload):
    data = require_json(payload)
    result = {}
    if 'title' in data:
        result['title'] = validate_title(data['title'])
    if 'description' in data:
        result['description'] = reject_nested(data['description'], 'Descrição inválida')
    if 'status' in data:
        result['status'] = validate_status(data['status'])
    if 'priority' in data:
        result['priority'] = validate_priority(data['priority'])
    if 'user_id' in data:
        result['user_id'] = optional_id(data['user_id'], 'user_id inválido')
    if 'category_id' in data:
        result['category_id'] = optional_id(data['category_id'], 'category_id inválido')
    if 'due_date' in data:
        result['due_date'] = parse_due_date(data['due_date'], 'Formato de data inválido') if data['due_date'] else None
    if 'tags' in data:
        result['tags'] = normalize_tags(data['tags'])
    return result


def validate_search_filters(args):
    filters = {'query': args.get('q', ''), 'status': args.get('status', '')}
    priority = args.get('priority', '')
    user_id = args.get('user_id', '')
    filters['priority'] = parse_int(priority, 'Prioridade inválida') if priority else None
    filters['user_id'] = parse_int(user_id, 'user_id inválido') if user_id else None
    return filters


# ---------- users ----------

def validate_email(email):
    if not isinstance(email, str) or not _EMAIL_RE.match(email):
        raise ValidationError('Email inválido')
    return email


def validate_role(role):
    if not isinstance(role, str) or role not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return role


def _password_ok(password):
    return isinstance(password, str) and len(password) >= MIN_PASSWORD_LENGTH


def validate_user_create(payload):
    data = require_json(payload)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    reject_nested(name, 'Nome inválido')
    validate_email(email)
    if not _password_ok(password):
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    return {'name': name, 'email': email, 'password': password, 'role': data.get('role', DEFAULT_ROLE)}


def validate_user_update(payload):
    data = require_json(payload)
    result = {}
    if 'name' in data:
        if not data['name']:
            raise ValidationError('Nome é obrigatório')
        result['name'] = reject_nested(data['name'], 'Nome inválido')
    if 'email' in data:
        result['email'] = validate_email(data['email'])
    if 'password' in data:
        if not _password_ok(data['password']):
            raise ValidationError('Senha muito curta')
        result['password'] = data['password']
    if 'role' in data:
        result['role'] = validate_role(data['role'])
    if 'active' in data:
        result['active'] = validate_active(data['active'])
    return result


def validate_login(payload):
    data = require_json(payload)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha devem ser texto')
    return email, password


# ---------- categories ----------

def validate_category_create(payload):
    data = require_json(payload)
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')
    return {
        'name': reject_nested(name, 'Nome inválido'),
        'description': reject_nested(data.get('description', ''), 'Descrição inválida'),
        'color': reject_nested(data.get('color', DEFAULT_COLOR), 'Cor inválida'),
    }


def validate_category_update(payload):
    data = require_json(payload, allow_empty=True)
    if 'name' in data and data['name'] is None:
        raise ValidationError('Nome é obrigatório')
    return {key: reject_nested(data[key], f'Campo {key} inválido')
            for key in ('name', 'description', 'color') if key in data}
