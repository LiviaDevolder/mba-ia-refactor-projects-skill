import logging

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from src.controllers.base import ACCESS_DENIED, ensure_owner_or_admin, find_or_404
from src.models import Category, Task, User
from src.utils import constants as c
from src.utils import validators
from src.utils.clock import utcnow
from src.utils.errors import ForbiddenError

logger = logging.getLogger(__name__)


class TaskController:
    def __init__(self, session):
        self.session = session

    def _visible(self, actor, *columns):
        """Consulta base: quem não é admin só enxerga as próprias tasks."""
        query = self.session.query(*(columns or (Task,)))
        if not actor.is_admin:
            query = query.filter(Task.user_id == actor.user_id)
        return query

    def _find(self, task_id, actor):
        task = find_or_404(self.session, Task, task_id, 'Task não encontrada')
        ensure_owner_or_admin(actor, task.user_id)
        return task

    def list(self, actor):
        tasks = self._visible(actor).options(joinedload(Task.user), joinedload(Task.category)) \
            .order_by(Task.id).all()
        return [{
            **task.to_dict(),
            'overdue': task.is_overdue(),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        } for task in tasks]

    def get(self, task_id, actor):
        task = self._find(task_id, actor)
        return {**task.to_dict(), 'overdue': task.is_overdue()}

    def search(self, filters, actor):
        tasks = self._visible(actor)
        term = filters.get('q', '')
        if term:
            term = validators.text(term, c.MAX_SEARCH_LENGTH, 'Busca inválida')
            tasks = tasks.filter(Task.title.like(f'%{term}%') | Task.description.like(f'%{term}%'))
        if filters.get('status'):
            tasks = tasks.filter(Task.status == filters['status'])
        if filters.get('priority'):
            tasks = tasks.filter(
                Task.priority == validators.integer_param(filters['priority'], 'Prioridade inválida'))
        if filters.get('user_id'):
            tasks = tasks.filter(
                Task.user_id == validators.integer_param(filters['user_id'], 'Usuário inválido'))
        return [task.to_dict() for task in tasks.order_by(Task.id).all()]

    def stats(self, actor):
        counts = dict(self._visible(actor, Task.status, func.count()).group_by(Task.status).all())
        total = sum(counts.values())
        overdue = sum(1 for task in self._visible(actor).filter(Task.due_date.isnot(None)) if task.is_overdue())
        done = counts.get(c.STATUS_DONE, 0)
        return {
            'total': total,
            **{status: counts.get(status, 0) for status in c.STATUSES},
            'overdue': overdue,
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        }

    def create(self, payload, actor):
        data = validators.require_object(payload)
        fields = {
            'title': validators.title(data.get('title')),
            'description': validators.optional_text(data.get('description', ''), c.MAX_TASK_DESCRIPTION_LENGTH),
            'status': validators.status(data.get('status', c.STATUS_PENDING)),
            'priority': validators.priority(data.get('priority', c.DEFAULT_PRIORITY)),
            'user_id': validators.reference_id(data.get('user_id')),
            'category_id': validators.reference_id(data.get('category_id')),
            'due_date': validators.due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'),
            'tags': validators.tags(data.get('tags') or None),
        }
        if not actor.is_admin:
            if fields['user_id'] is None:
                fields['user_id'] = actor.user_id
            elif fields['user_id'] != actor.user_id:
                raise ForbiddenError(ACCESS_DENIED)
        self._check_references(fields)

        task = Task(**fields)
        self.session.add(task)
        self.session.commit()
        logger.info('Task %s criada', task.id)
        return task.to_dict()

    def update(self, task_id, payload, actor):
        task = self._find(task_id, actor)
        data = validators.require_object(payload)
        rules = {
            'title': validators.title,
            'description': lambda v: validators.optional_text(v, c.MAX_TASK_DESCRIPTION_LENGTH),
            'status': validators.status,
            'priority': validators.priority,
            'user_id': validators.reference_id,
            'category_id': validators.reference_id,
            'due_date': lambda v: validators.due_date(v, 'Formato de data inválido'),
            'tags': validators.tags,
        }
        fields = {name: rule(data[name]) for name, rule in rules.items() if name in data}
        if 'user_id' in fields and not actor.is_admin and fields['user_id'] != actor.user_id:
            raise ForbiddenError(ACCESS_DENIED)
        self._check_references(fields)

        for name, value in fields.items():
            setattr(task, name, value)
        task.updated_at = utcnow()
        self.session.commit()
        logger.info('Task %s atualizada', task_id)
        return task.to_dict()

    def delete(self, task_id, actor):
        self.session.delete(self._find(task_id, actor))
        self.session.commit()
        logger.info('Task %s deletada', task_id)

    def _check_references(self, fields):
        if fields.get('user_id') is not None:
            find_or_404(self.session, User, fields['user_id'], 'Usuário não encontrado')
        if fields.get('category_id') is not None:
            find_or_404(self.session, Category, fields['category_id'], 'Categoria não encontrada')
