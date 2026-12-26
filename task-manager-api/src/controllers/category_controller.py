from sqlalchemy import delete, func, update

from src.controllers.base import find_or_404
from src.models import Category, Task
from src.utils import constants as c
from src.utils import validators

NOT_FOUND = 'Categoria não encontrada'


class CategoryController:
    def __init__(self, session):
        self.session = session

    def list(self, actor=None):
        categories = self.session.query(Category).order_by(Category.id).all()
        result = [category.to_dict() for category in categories]
        if actor and actor.is_admin:
            counts = dict(self.session.query(Task.category_id, func.count()).group_by(Task.category_id).all())
            for item in result:
                item['task_count'] = counts.get(item['id'], 0)
        return result

    def create(self, payload):
        data = validators.require_object(payload)
        category = Category(
            name=validators.category_name(data.get('name')),
            description=validators.optional_text(data.get('description', ''), c.MAX_CATEGORY_DESCRIPTION_LENGTH),
            color=validators.color(data.get('color', c.DEFAULT_COLOR)),
        )
        self.session.add(category)
        self.session.commit()
        return category.to_dict()

    def update(self, category_id, payload):
        category = find_or_404(self.session, Category, category_id, NOT_FOUND)
        data = validators.require_dict(payload)  # {} é aceito e não altera nada
        rules = {
            'name': validators.category_name,
            'description': lambda v: validators.optional_text(v, c.MAX_CATEGORY_DESCRIPTION_LENGTH),
            'color': validators.color,
        }
        fields = {name: rule(data[name]) for name, rule in rules.items() if name in data}
        for name, value in fields.items():
            setattr(category, name, value)
        self.session.commit()
        return category.to_dict()

    def delete(self, category_id):
        find_or_404(self.session, Category, category_id, NOT_FOUND)
        self.session.execute(update(Task).where(Task.category_id == category_id).values(category_id=None))
        self.session.execute(delete(Category).where(Category.id == category_id))
        self.session.commit()
