import logging

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING,
)
from utils.errors import ForbiddenError, NotFoundError
from utils.helpers import calculate_percentage, utcnow
from utils.validators import parse_query_integer, validate_task

logger = logging.getLogger(__name__)


class TaskController:
    def __init__(self, session):
        self._session = session

    def list_tasks(self, actor):
        """Admin vê todas as tasks; os demais, só as próprias."""
        owner_id = None if actor.is_admin else actor.user_id
        return [
            {
                **task.to_dict(),
                'overdue': task.is_overdue(),
                'user_name': task.user.name if task.user else None,
                'category_name': task.category.name if task.category else None,
            }
            for task in Task.list_with_relations(self._session, owner_id)
        ]

    def get_task(self, task_id, actor):
        task = self._find_managed(task_id, actor)
        return {**task.to_dict(), 'overdue': task.is_overdue()}

    def search(self, actor, text, status, priority, user_id):
        owner_id = parse_query_integer(user_id, 'user_id inválido')
        if not actor.is_admin:
            owner_id = actor.user_id if owner_id is None else owner_id
            if not actor.can_manage(owner_id):
                raise ForbiddenError('Sem permissão para ver tasks de outro usuário')
        tasks = Task.search(
            self._session,
            text=text,
            status=status,
            priority=parse_query_integer(priority, 'Prioridade inválida'),
            user_id=owner_id,
        )
        return [task.to_dict() for task in tasks]

    def stats(self):
        by_status = Task.count_by_status(self._session)
        total = sum(by_status.values())
        done = by_status.get(STATUS_DONE, 0)
        return {
            'total': total,
            'pending': by_status.get(STATUS_PENDING, 0),
            'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
            'done': done,
            'cancelled': by_status.get(STATUS_CANCELLED, 0),
            'overdue': Task.count_overdue(self._session, utcnow()),
            'completion_rate': calculate_percentage(done, total),
        }

    def create(self, payload, actor):
        data = validate_task(payload)
        self._resolve_references(data, actor)
        task = Task(**data)
        self._session.add(task)
        self._session.commit()
        logger.info('Task criada: %s', task.id)
        return task.to_dict()

    def update(self, task_id, payload, actor):
        task = self._find_managed(task_id, actor)
        data = validate_task(payload, partial=True)
        self._resolve_references(data, actor)
        for field, value in data.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
        self._session.commit()
        logger.info('Task atualizada: %s', task.id)
        return task.to_dict()

    def delete(self, task_id, actor):
        self._session.delete(self._find_managed(task_id, actor))
        self._session.commit()
        logger.info('Task deletada: %s', task_id)

    def _find(self, task_id):
        task = Task.find_by_id(self._session, task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    def _find_managed(self, task_id, actor):
        task = self._find(task_id)
        if not actor.can_manage(task.user_id):
            raise ForbiddenError('Sem permissão para acessar esta task')
        return task

    def _resolve_references(self, data, actor):
        """Define o dono permitido para quem chama e confere se dono e categoria existem."""
        if 'user_id' in data and not actor.is_admin:
            if data['user_id'] is None:
                data['user_id'] = actor.user_id  # só admin deixa uma task sem dono
            elif data['user_id'] != actor.user_id:
                raise ForbiddenError('Sem permissão para atribuir tasks a outro usuário')
        if data.get('user_id') is not None and not User.find_by_id(self._session, data['user_id']):
            raise NotFoundError('Usuário não encontrado')
        if data.get('category_id') is not None and not Category.find_by_id(self._session, data['category_id']):
            raise NotFoundError('Categoria não encontrada')
