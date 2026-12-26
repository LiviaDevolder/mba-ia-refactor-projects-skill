"""Regras compartilhadas entre controllers."""
from src.utils.constants import MAX_DB_INT
from src.utils.errors import ForbiddenError, NotFoundError

ACCESS_DENIED = 'Acesso negado'


def find_or_404(session, model, record_id, message):
    record = session.get(model, record_id) if 0 < record_id <= MAX_DB_INT else None
    if record is None:
        raise NotFoundError(message)
    return record


def ensure_owner_or_admin(actor, owner_id):
    if not actor.is_admin and (owner_id is None or actor.user_id != owner_id):
        raise ForbiddenError(ACCESS_DENIED)
