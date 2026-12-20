"""Validação centralizada de payloads (substitui as regras copiadas nas rotas e o helper morto process_task_data)."""
import re
from datetime import datetime

from utils.constants import (
    DATE_FORMAT,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PASSWORD_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    VALID_ROLES,
    VALID_STATUSES,
)
from utils.errors import ValidationError

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def require_json(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload


def _optional_id(value, message):
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(message)
    return value


# ---------- Tasks ----------

def validate_title(title, required=True):
    if title is None or title == "":
        if required:
            raise ValidationError("Título é obrigatório")
        raise ValidationError("Título muito curto")
    if not isinstance(title, str):
        raise ValidationError("Título inválido")
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError("Título muito curto")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError("Título muito longo")
    return title


def validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError("Status inválido")
    return status


def validate_priority(value):
    if isinstance(value, bool):
        raise ValidationError("Prioridade inválida")
    try:
        priority = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Prioridade inválida")
    if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return priority


def parse_due_date(value, message):
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message)


def normalize_tags(tags):
    if tags is None or isinstance(tags, str):
        return tags
    if isinstance(tags, list) and all(isinstance(tag, str) for tag in tags):
        return ",".join(tags)
    raise ValidationError("Tags inválidas")


def validate_task_payload(payload, partial=False):
    """Retorna apenas os campos presentes e válidos. partial=True para update."""
    data = require_json(payload)
    result = {}

    if not partial or "title" in data:
        result["title"] = validate_title(data.get("title"), required=not partial)

    if "description" in data:
        result["description"] = data["description"]
    elif not partial:
        result["description"] = ""

    if "status" in data or not partial:
        result["status"] = validate_status(data.get("status", "pending"))

    if "priority" in data or not partial:
        result["priority"] = validate_priority(data.get("priority", 3))

    if "user_id" in data or not partial:
        result["user_id"] = _optional_id(data.get("user_id"), "Usuário inválido")

    if "category_id" in data or not partial:
        result["category_id"] = _optional_id(data.get("category_id"), "Categoria inválida")

    if "due_date" in data:
        message = "Formato de data inválido" if partial else "Formato de data inválido. Use YYYY-MM-DD"
        result["due_date"] = parse_due_date(data["due_date"], message) if data["due_date"] else None

    if "tags" in data:
        if partial or data["tags"]:
            result["tags"] = normalize_tags(data["tags"])

    return result


def parse_search_filters(args):
    filters = {"query": args.get("q", ""), "status": args.get("status", "")}
    for key, message in (("priority", "Prioridade inválida"), ("user_id", "Usuário inválido")):
        raw = args.get(key, "")
        try:
            filters[key] = int(raw) if raw else None
        except ValueError:
            raise ValidationError(message)
    return filters


# ---------- Users ----------

def validate_email(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError("Email inválido")
    return email


def validate_role(role):
    if role not in VALID_ROLES:
        raise ValidationError("Role inválido")
    return role


def validate_new_user(payload):
    data = require_json(payload)
    name, email, password = data.get("name"), data.get("email"), data.get("password")
    if not name:
        raise ValidationError("Nome é obrigatório")
    if not email:
        raise ValidationError("Email é obrigatório")
    if not password:
        raise ValidationError("Senha é obrigatória")
    if not isinstance(name, str):
        raise ValidationError("Nome inválido")
    validate_email(email)
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("Senha deve ter no mínimo 4 caracteres")
    # o role é validado depois da checagem de e-mail duplicado (ordem original)
    return {"name": name, "email": email, "password": password, "role": data.get("role", "user")}


def validate_user_update(payload):
    data = require_json(payload)
    result = {}
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"]:
            raise ValidationError("Nome é obrigatório")
        result["name"] = data["name"]
    if "email" in data:
        result["email"] = validate_email(data["email"])
    if "password" in data:
        if not isinstance(data["password"], str) or len(data["password"]) < MIN_PASSWORD_LENGTH:
            raise ValidationError("Senha muito curta")
        result["password"] = data["password"]
    if "role" in data:
        result["role"] = validate_role(data["role"])
    if "active" in data:
        if not isinstance(data["active"], bool):
            raise ValidationError("Campo active deve ser booleano")
        result["active"] = data["active"]
    return result


def validate_login(payload):
    data = require_json(payload)
    email, password = data.get("email"), data.get("password")
    if not email or not password:
        raise ValidationError("Email e senha são obrigatórios")
    return email, password


# ---------- Categories ----------

def validate_color(color):
    if not isinstance(color, str) or not COLOR_PATTERN.match(color):
        raise ValidationError("Cor inválida. Use o formato #RRGGBB")
    return color


def validate_category_payload(payload, partial=False):
    data = require_json(payload)
    result = {}
    if not partial or "name" in data:
        name = data.get("name")
        if not name or not isinstance(name, str):
            raise ValidationError("Nome é obrigatório")
        result["name"] = name
    if "description" in data:
        result["description"] = data["description"]
    elif not partial:
        result["description"] = ""
    if "color" in data:
        result["color"] = validate_color(data["color"])
    return result
