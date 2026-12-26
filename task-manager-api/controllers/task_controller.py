import logging

from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from controllers.common import find_or_404
from models.category import Category
from models.task import Task
from models.user import User
from utils import validators
from utils.clock import percentage, utcnow
from utils.constants import (DEFAULT_PRIORITY, FINAL_STATUSES, MAX_DESCRIPTION_LENGTH, STATUS_DONE,
                             STATUS_PENDING, VALID_STATUSES)
from utils.errors import ForbiddenError, ValidationError

logger = logging.getLogger(__name__)
NOT_FOUND = 'Task não encontrada'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class TaskController:
    def __init__(self, session, notifier):
        self.session = session
        self.notifier = notifier

    def list_all(self, actor):
        query = self._scoped(select(Task), actor).options(
            joinedload(Task.user), joinedload(Task.category)).order_by(Task.id)
        now = utcnow()
        return [{
            **task.to_dict(),
            'overdue': task.is_overdue(now),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        } for task in self.session.scalars(query)]

    def get(self, task_id, actor):
        task = self._find_owned(task_id, actor)
        return {**task.to_dict(), 'overdue': task.is_overdue()}

    def search(self, filters, actor):
        query = self._scoped(select(Task), actor)
        term = filters.get('q', '')
        if term:
            term = validators.text(term, 'Busca inválida', MAX_DESCRIPTION_LENGTH)
            query = query.where(or_(Task.title.like(f'%{term}%'), Task.description.like(f'%{term}%')))
        if filters.get('status'):
            query = query.where(Task.status == validators.text(filters['status'], 'Status inválido'))
        if filters.get('priority'):
            query = query.where(Task.priority == validators.integer(filters['priority'], 'Prioridade inválida'))
        if filters.get('user_id'):
            query = query.where(Task.user_id == validators.integer(filters['user_id'], 'Usuário inválido'))
        return [task.to_dict() for task in self.session.scalars(query.order_by(Task.id))]

    def stats(self, actor):
        counts = dict(self.session.execute(
            self._scoped(select(Task.status, func.count()), actor).group_by(Task.status)).all())
        total = sum(counts.values())
        overdue = self.session.scalar(self._scoped(select(func.count(Task.id)), actor).where(
            Task.due_date < utcnow(),
            or_(Task.status.is_(None), Task.status.not_in(FINAL_STATUSES))))
        return {
            'total': total,
            **{status: counts.get(status, 0) for status in VALID_STATUSES},
            'overdue': overdue,
            'completion_rate': percentage(counts.get(STATUS_DONE, 0), total),
        }

    def create(self, payload, actor):
        data = validators.require_object(payload)
        if not data.get('title'):
            raise ValidationError('Título é obrigatório')
        fields = {
            'title': validators.title(data['title']),
            'description': validators.description(data.get('description', '')),
            'status': validators.status(data.get('status', STATUS_PENDING)),
            'priority': validators.priority(data.get('priority', DEFAULT_PRIORITY)),
            'due_date': validators.due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'),
            'tags': validators.tags(data.get('tags')),
        }
        user_id = validators.optional_reference(data.get('user_id'), 'Usuário inválido')
        if not actor.is_admin:
            # Usuário comum é sempre o dono do que cria.
            if user_id is not None and user_id != actor.user_id:
                raise ForbiddenError('Acesso negado')
            user_id = actor.user_id
        assignee = self._user(user_id)
        category_id = validators.optional_reference(data.get('category_id'), 'Categoria inválida')
        self._check_category(category_id)

        task = Task(user_id=user_id, category_id=category_id, **fields)
        self.session.add(task)
        self.session.commit()
        logger.info('Task %s criada', task.id)
        self._notify(assignee, task, actor)
        return task

    def update(self, task_id, payload, actor):
        task = self._find_owned(task_id, actor)
        data = validators.require_object(payload)
        parsers = {
            'title': validators.title,
            'description': validators.description,
            'status': validators.status,
            'priority': validators.priority,
            'due_date': lambda value: validators.due_date(value, 'Formato de data inválido'),
            'tags': validators.tags,
        }
        changes = {field: parse(data[field]) for field, parse in parsers.items() if field in data}

        assignee = None
        if 'user_id' in data:
            user_id = validators.optional_reference(data['user_id'], 'Usuário inválido')
            if not actor.is_admin and user_id != actor.user_id:
                raise ForbiddenError('Acesso negado')
            if user_id != task.user_id:
                assignee = self._user(user_id)
            changes['user_id'] = user_id
        if 'category_id' in data:
            changes['category_id'] = validators.optional_reference(data['category_id'], 'Categoria inválida')
            self._check_category(changes['category_id'])

        for field, value in changes.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
        self.session.commit()
        logger.info('Task %s atualizada', task.id)
        self._notify(assignee, task, actor)
        return task

    def delete(self, task_id, actor):
        task = self._find_owned(task_id, actor)
        self.session.delete(task)
        self.session.commit()
        logger.info('Task %s apagada', task_id)

    def _notify(self, assignee, task, actor):
        # Só quando um admin atribui a outra pessoa: auto-atribuição permitiria a um cadastro
        # anônimo disparar e-mail, com texto próprio, para qualquer endereço.
        if assignee and assignee.id != actor.user_id:
            self.notifier.notify_task_assigned(assignee, task)

    def _scoped(self, query, actor):
        return query if actor.is_admin else query.where(Task.user_id == actor.user_id)

    def _find_owned(self, task_id, actor):
        task = find_or_404(self.session, Task, task_id, NOT_FOUND)
        actor.require_owner(task.user_id)
        return task

    def _user(self, user_id):
        if user_id is None:
            return None
        return find_or_404(self.session, User, user_id, USER_NOT_FOUND)

    def _check_category(self, category_id):
        if category_id is not None:
            find_or_404(self.session, Category, category_id, CATEGORY_NOT_FOUND)
