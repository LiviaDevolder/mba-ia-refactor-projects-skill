import logging

from models.category import Category
from models.task import Task
from utils.errors import NotFoundError
from utils.validators import validate_category

logger = logging.getLogger(__name__)


class CategoryController:
    def __init__(self, session):
        self._session = session

    def list_categories(self):
        task_counts = Task.count_by_category(self._session)
        return [
            {**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
            for category in Category.list_all(self._session)
        ]

    def create(self, payload):
        category = Category(**validate_category(payload))
        self._session.add(category)
        self._session.commit()
        logger.info('Categoria criada: %s', category.id)
        return category.to_dict()

    def update(self, category_id, payload):
        category = self._find(category_id)
        for field, value in validate_category(payload, partial=True).items():
            setattr(category, field, value)
        self._session.commit()
        logger.info('Categoria atualizada: %s', category_id)
        return category.to_dict()

    def delete(self, category_id):
        self._session.delete(self._find(category_id))
        self._session.commit()
        logger.info('Categoria deletada: %s', category_id)

    def _find(self, category_id):
        category = Category.find_by_id(self._session, category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category
