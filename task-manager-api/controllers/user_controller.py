import logging

from sqlalchemy import func

from controllers.base import BaseController
from models.task import Task
from models.user import User
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from utils.validators import validate_login, validate_role, validate_user_create, validate_user_update

logger = logging.getLogger(__name__)


class UserController(BaseController):
    def __init__(self, session, token_service):
        super().__init__(session)
        self.tokens = token_service

    def get_or_404(self, user_id):
        user = self.session.get(User, user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        return user

    def _email_taken(self, email, exclude_id=None):
        existing = User.query.filter_by(email=email).first()
        return existing is not None and existing.id != exclude_id

    def list_with_task_count(self):
        task_counts = dict(
            self.session.query(Task.user_id, func.count(Task.id)).group_by(Task.user_id).all()
        )
        result = []
        for user in User.query.order_by(User.id).all():
            data = user.to_dict()
            data['task_count'] = task_counts.get(user.id, 0)
            result.append(data)
        return result

    def detail_with_tasks(self, user_id):
        user = self.get_or_404(user_id)
        data = user.to_dict()
        data['tasks'] = [task.to_dict() for task in self._tasks_of(user_id)]
        return data

    def tasks_summary(self, user_id):
        self.get_or_404(user_id)
        return [task.to_summary_dict() for task in self._tasks_of(user_id)]

    def _tasks_of(self, user_id):
        return Task.query.filter_by(user_id=user_id).order_by(Task.id).all()

    def create(self, payload):
        data = validate_user_create(payload)
        if self._email_taken(data['email']):
            raise ConflictError('Email já cadastrado')
        validate_role(data['role'])
        user = User(name=data['name'], email=data['email'], role=data['role'])
        user.set_password(data['password'])
        self.session.add(user)
        self.commit()
        logger.info('Usuário criado: %s', user.id)
        return user

    def update(self, user_id, payload):
        user = self.get_or_404(user_id)
        changes = validate_user_update(payload)
        if 'email' in changes and self._email_taken(changes['email'], exclude_id=user_id):
            raise ConflictError('Email já cadastrado')
        password = changes.pop('password', None)
        if password is not None:
            user.set_password(password)
        for field, value in changes.items():
            setattr(user, field, value)
        self.commit()
        return user

    def delete(self, user_id):
        """Remove o usuário e suas tasks numa única transação."""
        user = self.get_or_404(user_id)
        Task.query.filter_by(user_id=user_id).delete(synchronize_session=False)
        self.session.delete(user)
        self.commit()
        logger.info('Usuário deletado: %s', user_id)

    def login(self, payload):
        email, password = validate_login(payload)
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self.tokens.issue(user.id),
        }
