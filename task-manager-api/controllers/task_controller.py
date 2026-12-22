import logging

from controllers.base import get_or_404
from models import Category, Task, User
from utils.constants import DEFAULT_PRIORITY, DEFAULT_STATUS
from utils.dates import utcnow
from utils.errors import ForbiddenError
from utils.validators import (
    optional_text, parse_query_int, require_json, validate_due_date, validate_priority,
    validate_status, validate_tags, validate_title,
)

logger = logging.getLogger(__name__)

USER_NOT_FOUND = "Usuário não encontrado"
CATEGORY_NOT_FOUND = "Categoria não encontrada"
TASK_NOT_FOUND = "Task não encontrada"


class TaskController:
    def __init__(self, session, notifications):
        self.session = session
        self.notifications = notifications

    # ---- leitura ------------------------------------------------------------
    def list(self):
        now = utcnow()
        return [task.to_list_dict(now) for task in Task.list_with_relations(self.session)]

    def get(self, task_id):
        return get_or_404(self.session, Task, task_id, TASK_NOT_FOUND).to_detail_dict()

    def search(self, text, status, priority, user_id):
        priority = parse_query_int(priority, "Prioridade inválida") if priority else None
        user_id = parse_query_int(user_id, "Usuário inválido") if user_id else None
        tasks = Task.search(self.session, text=text, status=status, priority=priority, user_id=user_id)
        return [task.to_dict() for task in tasks]

    def stats(self):
        total = Task.count_all(self.session)
        by_status = Task.count_by_status(self.session)
        return {
            'total': total,
            **by_status,
            'overdue': len(Task.overdue(self.session, utcnow())),
            'completion_rate': round(by_status['done'] / total * 100, 2) if total > 0 else 0,
        }

    # ---- escrita ------------------------------------------------------------
    def create(self, payload, actor):
        data = require_json(payload)
        title = validate_title(data.get('title'), required=True)
        description = optional_text(data.get('description', ''), "Descrição inválida")
        status = validate_status(data.get('status', DEFAULT_STATUS))
        priority = validate_priority(data.get('priority', DEFAULT_PRIORITY))
        assignee = self._assignee(data.get('user_id'), actor)
        category = self._category(data.get('category_id'))
        due_date = validate_due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD')
        tags = validate_tags(data.get('tags')) if data.get('tags') else None

        task = Task(title=title, description=description, status=status, priority=priority,
                    user=assignee, category=category, due_date=due_date, tags=tags)
        self.session.add(task)
        self.session.commit()
        logger.info("Task criada: %s", task.id)
        if assignee:
            self.notifications.task_assigned(assignee, task)
        return task.to_dict()

    def update(self, task_id, payload, actor):
        task = get_or_404(self.session, Task, task_id, TASK_NOT_FOUND)
        self._authorize(task, actor)
        data = require_json(payload)
        previous_assignee = task.user_id

        if 'title' in data:
            task.title = validate_title(data['title'], required=False)
        if 'description' in data:
            task.description = optional_text(data['description'], "Descrição inválida")
        if 'status' in data:
            task.status = validate_status(data['status'])
        if 'priority' in data:
            task.priority = validate_priority(data['priority'])
        if 'user_id' in data:
            task.user = self._assignee(data['user_id'], actor)
        if 'category_id' in data:
            task.category = self._category(data['category_id'])
        if 'due_date' in data:
            task.due_date = validate_due_date(data['due_date'], 'Formato de data inválido')
        if 'tags' in data:
            task.tags = validate_tags(data['tags'])
        task.updated_at = utcnow()

        self.session.commit()
        logger.info("Task atualizada: %s", task.id)
        if task.user and task.user_id != previous_assignee:
            self.notifications.task_assigned(task.user, task)
        return task.to_dict()

    def delete(self, task_id, actor):
        task = get_or_404(self.session, Task, task_id, TASK_NOT_FOUND)
        self._authorize(task, actor)
        self.session.delete(task)
        self.session.commit()
        logger.info("Task deletada: %s", task_id)

    # ---- regras auxiliares --------------------------------------------------
    @staticmethod
    def _authorize(task, actor):
        if not actor.can_act_for(task.user_id):
            raise ForbiddenError("Sem permissão para alterar esta task")

    def _assignee(self, raw_user_id, actor):
        if not raw_user_id:
            # sem responsável só por admin; usuário comum fica como responsável (não perde a task)
            if actor.is_admin:
                return None
            return get_or_404(self.session, User, actor.user_id, USER_NOT_FOUND)
        user = get_or_404(self.session, User, raw_user_id, USER_NOT_FOUND)
        if not actor.can_act_for(user.id):
            raise ForbiddenError("Sem permissão para atribuir tasks a outro usuário")
        return user

    def _category(self, raw_category_id):
        if not raw_category_id:
            return None
        return get_or_404(self.session, Category, raw_category_id, CATEGORY_NOT_FOUND)
