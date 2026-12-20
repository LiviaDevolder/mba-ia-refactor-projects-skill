import logging

from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class BaseController:
    """Base com a sessão injetada e commit transacional (rollback em falha)."""

    def __init__(self, session):
        self.session = session

    def commit(self):
        try:
            self.session.commit()
        except SQLAlchemyError:
            self.session.rollback()
            logger.exception('Falha ao gravar no banco')
            raise
