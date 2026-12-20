import logging

from database import db
from models import Category, Task
from utils.errors import NotFoundError
from utils.validators import validate_category_payload

logger = logging.getLogger(__name__)


class CategoryController:
    def __init__(self, session):
        self.session = session

    def list_categories(self):
        categories = self.session.execute(db.select(Category).order_by(Category.id)).scalars().all()
        task_counts = dict(
            self.session.execute(db.select(Task.category_id, db.func.count()).group_by(Task.category_id)).all()
        )
        result = []
        for category in categories:
            data = category.to_dict()
            data["task_count"] = task_counts.get(category.id, 0)
            result.append(data)
        return result

    def create(self, payload):
        data = validate_category_payload(payload, partial=False)
        category = Category(**data)
        self.session.add(category)
        self.session.commit()
        return category.to_dict()

    def update(self, category_id, payload):
        category = self._get_or_404(category_id)
        for field, value in validate_category_payload(payload, partial=True).items():
            setattr(category, field, value)
        self.session.commit()
        return category.to_dict()

    def delete(self, category_id):
        category = self._get_or_404(category_id)
        # o relacionamento desassocia as tasks (category_id = NULL) na mesma transação
        self.session.delete(category)
        self.session.commit()
        logger.info("Categoria deletada: %s", category_id)

    def _get_or_404(self, category_id):
        category = self.session.get(Category, category_id)
        if not category:
            raise NotFoundError("Categoria não encontrada")
        return category
