from utils.errors import NotFoundError
from utils.validators import parse_id


def get_or_404(session, model, raw_id, message):
    entity_id = parse_id(raw_id)
    entity = session.get(model, entity_id) if entity_id is not None else None
    if entity is None:
        raise NotFoundError(message)
    return entity
