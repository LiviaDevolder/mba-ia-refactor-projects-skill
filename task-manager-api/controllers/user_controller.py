import logging

from sqlalchemy.exc import IntegrityError

from models.task import Task
from models.user import User
from utils.constants import DEFAULT_ROLE
from utils.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from utils.validators import validate_new_user, validate_user_changes

logger = logging.getLogger(__name__)

PRIVILEGED_FIELDS = ('role', 'active')
USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')


class UserController:
    def __init__(self, session):
        self._session = session

    def list_users(self):
        task_counts = Task.count_by_user(self._session)
        return [
            {**user.to_dict(), 'task_count': task_counts.get(user.id, 0)}
            for user in User.list_all(self._session)
        ]

    def get_user(self, user_id, actor):
        user = self._find_managed(user_id, actor)
        tasks = Task.list_by_user(self._session, user_id)
        return {**user.to_dict(), 'tasks': [task.to_dict() for task in tasks]}

    def list_user_tasks(self, user_id, actor):
        self._find_managed(user_id, actor)
        result = []
        for task in Task.list_by_user(self._session, user_id):
            task_data = task.to_dict()
            summary = {field: task_data[field] for field in USER_TASK_FIELDS}
            result.append({**summary, 'overdue': task.is_overdue()})
        return result

    def create(self, payload, actor):
        data = validate_new_user(payload)
        if data['role'] != DEFAULT_ROLE and not (actor and actor.is_admin):
            raise ForbiddenError('Só administradores definem o role')
        self._ensure_email_available(data['email'])

        user = User(name=data['name'], email=data['email'], role=data['role'])
        user.set_password(data['password'])
        self._session.add(user)
        self._commit()
        logger.info('Usuário criado: %s', user.id)
        return user.to_dict()

    def update(self, user_id, payload, actor):
        user = self._find_managed(user_id, actor)
        data = validate_user_changes(payload)
        if not actor.is_admin:
            self._check_restricted_changes(user, payload, data)
        if 'email' in data:
            self._ensure_email_available(data['email'], user_id)

        new_password = data.pop('password', None)
        for field, value in data.items():
            setattr(user, field, value)
        if new_password is not None:
            user.set_password(new_password)
        self._commit()
        logger.info('Usuário atualizado: %s', user_id)
        return user.to_dict()

    def delete(self, user_id, actor):
        user = self._find_managed(user_id, actor)
        Task.delete_by_user(self._session, user_id)
        self._session.delete(user)
        self._session.commit()
        logger.info('Usuário deletado: %s', user_id)

    def _find_managed(self, user_id, actor):
        # A permissão vem antes da busca para não revelar quais ids existem.
        if not actor.can_manage(user_id):
            raise ForbiddenError('Sem permissão para acessar este usuário')
        user = User.find_by_id(self._session, user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    @staticmethod
    def _check_restricted_changes(user, payload, data):
        if any(field in data for field in PRIVILEGED_FIELDS):
            raise ForbiddenError('Só administradores alteram role e active')
        if 'password' in data:
            current_password = payload.get('current_password')
            if not isinstance(current_password, str) or not current_password:
                raise ValidationError('Senha atual é obrigatória')
            if not user.check_password(current_password):
                raise ForbiddenError('Senha atual incorreta')

    def _ensure_email_available(self, email, user_id=None):
        existing = User.find_by_email(self._session, email)
        if existing and existing.id != user_id:
            raise ConflictError('Email já cadastrado')

    def _commit(self):
        try:
            self._session.commit()
        except IntegrityError:  # e-mail gravado por outra requisição após a checagem
            self._session.rollback()
            raise ConflictError('Email já cadastrado') from None
