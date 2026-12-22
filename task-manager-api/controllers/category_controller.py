from controllers.base import get_or_404
from models import Category
from utils.constants import DEFAULT_COLOR
from utils.validators import optional_text, require_json, validate_color, validate_name

CATEGORY_NOT_FOUND = "Categoria não encontrada"


class CategoryController:
    def __init__(self, session):
        self.session = session

    def list(self):
        return [{**category.to_dict(), 'task_count': task_count}
                for category, task_count in Category.list_with_task_counts(self.session)]

    def create(self, payload):
        data = require_json(payload)
        category = Category(
            name=validate_name(data.get('name')),
            description=optional_text(data.get('description', ''), 'Descrição inválida'),
            color=validate_color(data.get('color', DEFAULT_COLOR)),
        )
        self.session.add(category)
        self.session.commit()
        return category.to_dict()

    def update(self, category_id, payload):
        category = get_or_404(self.session, Category, category_id, CATEGORY_NOT_FOUND)
        data = require_json(payload, allow_empty=True)
        if 'name' in data:
            category.name = validate_name(data['name'])
        if 'description' in data:
            category.description = optional_text(data['description'], 'Descrição inválida')
        if 'color' in data:
            category.color = validate_color(data['color'])
        self.session.commit()
        return category.to_dict()

    def delete(self, category_id):
        category = get_or_404(self.session, Category, category_id, CATEGORY_NOT_FOUND)
        category.detach_tasks(self.session)
        self.session.delete(category)
        self.session.commit()
