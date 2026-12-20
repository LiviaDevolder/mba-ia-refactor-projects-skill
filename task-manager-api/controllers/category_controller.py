import logging

from sqlalchemy import func

from controllers.base import BaseController
from models.category import Category
from models.task import Task
from utils.errors import NotFoundError
from utils.validators import validate_category_create, validate_category_update

logger = logging.getLogger(__name__)


class CategoryController(BaseController):
    def get_or_404(self, category_id):
        category = self.session.get(Category, category_id)
        if not category:
            raise NotFoundError('Categoria não encontrada')
        return category

    def list_with_task_count(self):
        task_counts = dict(
            self.session.query(Task.category_id, func.count(Task.id)).group_by(Task.category_id).all()
        )
        result = []
        for category in Category.query.order_by(Category.id).all():
            data = category.to_dict()
            data['task_count'] = task_counts.get(category.id, 0)
            result.append(data)
        return result

    def create(self, payload):
        category = Category(**validate_category_create(payload))
        self.session.add(category)
        self.commit()
        return category

    def update(self, category_id, payload):
        category = self.get_or_404(category_id)
        for field, value in validate_category_update(payload).items():
            setattr(category, field, value)
        self.commit()
        return category

    def delete(self, category_id):
        """Desassocia as tasks da categoria e a remove, numa única transação."""
        category = self.get_or_404(category_id)
        Task.query.filter_by(category_id=category_id).update(
            {Task.category_id: None}, synchronize_session=False
        )
        self.session.delete(category)
        self.commit()
        logger.info('Categoria deletada: %s', category_id)
