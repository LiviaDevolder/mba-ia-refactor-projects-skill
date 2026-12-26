from sqlalchemy import func, select

from controllers.common import find_or_404
from models.category import Category
from models.task import Task
from utils import validators
from utils.constants import DEFAULT_COLOR, MAX_CATEGORY_DESCRIPTION_LENGTH
from utils.errors import ValidationError

NOT_FOUND = 'Categoria não encontrada'


class CategoryController:
    def __init__(self, session):
        self.session = session

    def list_all(self, actor=None):
        categories = self.session.scalars(select(Category).order_by(Category.id))
        if not (actor and actor.is_admin):
            return [category.to_dict() for category in categories]
        counts = dict(self.session.execute(
            select(Task.category_id, func.count()).group_by(Task.category_id)).all())
        return [{**category.to_dict(), 'task_count': counts.get(category.id, 0)} for category in categories]

    def create(self, payload):
        data = validators.require_object(payload)
        if not data.get('name'):
            raise ValidationError('Nome é obrigatório')
        color = data.get('color')
        category = Category(
            name=validators.name(data['name']),
            description=validators.description(data.get('description', ''), MAX_CATEGORY_DESCRIPTION_LENGTH),
            color=DEFAULT_COLOR if color is None else validators.color(color))
        self.session.add(category)
        self.session.commit()
        return category

    def update(self, category_id, payload):
        category = find_or_404(self.session, Category, category_id, NOT_FOUND)
        data = validators.require_object(payload, allow_empty=True)
        changes = {}
        if 'name' in data:
            changes['name'] = validators.name(data['name'])
        if 'description' in data:
            changes['description'] = validators.description(data['description'], MAX_CATEGORY_DESCRIPTION_LENGTH)
        if 'color' in data:
            changes['color'] = validators.color(data['color'])
        for field, value in changes.items():
            setattr(category, field, value)
        self.session.commit()
        return category

    def delete(self, category_id):
        category = find_or_404(self.session, Category, category_id, NOT_FOUND)
        # O relacionamento do ORM anula tasks.category_id na mesma transação.
        self.session.delete(category)
        self.session.commit()
