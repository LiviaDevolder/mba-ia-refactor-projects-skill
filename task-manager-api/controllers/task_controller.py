import logging

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from controllers.base import BaseController
from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import FINAL_STATUSES, VALID_STATUSES
from utils.errors import NotFoundError
from utils.time import utcnow
from utils.validators import validate_search_filters, validate_task_create, validate_task_update

logger = logging.getLogger(__name__)


class TaskController(BaseController):
    def __init__(self, session, notification_service=None):
        super().__init__(session)
        self.notifications = notification_service

    # ----- consultas -----

    def get_or_404(self, task_id):
        task = self.session.get(Task, task_id)
        if not task:
            raise NotFoundError('Task não encontrada')
        return task

    def list_with_details(self):
        tasks = (Task.query
                 .options(joinedload(Task.user), joinedload(Task.category))
                 .order_by(Task.id)
                 .all())
        now = utcnow()
        result = []
        for task in tasks:
            data = task.to_dict()
            data['overdue'] = task.is_overdue(now)
            data['user_name'] = task.user.name if task.user else None
            data['category_name'] = task.category.name if task.category else None
            result.append(data)
        return result

    def detail(self, task_id):
        task = self.get_or_404(task_id)
        data = task.to_dict()
        data['overdue'] = task.is_overdue()
        return data

    def search(self, args):
        filters = validate_search_filters(args)
        query = Task.query
        if filters['query']:
            pattern = f"%{filters['query']}%"
            query = query.filter(Task.title.like(pattern) | Task.description.like(pattern))
        if filters['status']:
            query = query.filter(Task.status == filters['status'])
        if filters['priority'] is not None:
            query = query.filter(Task.priority == filters['priority'])
        if filters['user_id'] is not None:
            query = query.filter(Task.user_id == filters['user_id'])
        return [task.to_dict() for task in query.order_by(Task.id).all()]

    def stats(self):
        counts = dict(
            self.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
        )
        total = sum(counts.values())
        done = counts.get('done', 0)
        stats = {'total': total}
        for status in VALID_STATUSES:
            stats[status] = counts.get(status, 0)
        stats['overdue'] = self.count_overdue()
        stats['completion_rate'] = round((done / total) * 100, 2) if total > 0 else 0
        return stats

    def count_overdue(self, now=None):
        now = now or utcnow()
        return Task.query.filter(
            Task.due_date.isnot(None), Task.due_date < now, Task.status.notin_(FINAL_STATUSES)
        ).count()

    # ----- escrita -----

    def _ensure_references(self, user_id, category_id):
        user = None
        if user_id:
            user = self.session.get(User, user_id)
            if not user:
                raise NotFoundError('Usuário não encontrado')
        if category_id:
            if not self.session.get(Category, category_id):
                raise NotFoundError('Categoria não encontrada')
        return user

    def create(self, payload):
        data = validate_task_create(payload)
        user = self._ensure_references(data['user_id'], data['category_id'])
        task = Task(**data)
        self.session.add(task)
        self.commit()
        logger.info('Task criada: %s', task.id)
        if user and self.notifications:
            self.notifications.notify_task_assigned(user, task)
        return task

    def update(self, task_id, payload):
        task = self.get_or_404(task_id)
        changes = validate_task_update(payload)
        self._ensure_references(changes.get('user_id'), changes.get('category_id'))
        for field, value in changes.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
        self.commit()
        logger.info('Task atualizada: %s', task.id)
        return task

    def delete(self, task_id):
        task = self.get_or_404(task_id)
        self.session.delete(task)
        self.commit()
        logger.info('Task deletada: %s', task_id)
