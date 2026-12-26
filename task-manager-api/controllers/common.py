from utils.constants import MAX_DB_INTEGER
from utils.errors import NotFoundError


def find_or_404(session, model, record_id, message):
    record = session.get(model, record_id) if 0 < record_id <= MAX_DB_INTEGER else None
    if record is None:
        raise NotFoundError(message)
    return record
