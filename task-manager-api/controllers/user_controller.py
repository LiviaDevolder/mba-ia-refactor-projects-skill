import logging

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from controllers.common import find_or_404
from models.task import Task
from models.user import User
from utils import validators
from utils.clock import utcnow
from utils.constants import ROLE_USER
from utils.errors import ConflictError, ForbiddenError, ValidationError

logger = logging.getLogger(__name__)
NOT_FOUND = 'Usuário não encontrado'
DUPLICATE_EMAIL = 'Email já cadastrado'
PRIVILEGED_FIELDS = ('role', 'active')


class UserController:
    def __init__(self, session):
        self.session = session

    def list_all(self):
        counts = dict(self.session.execute(
            select(Task.user_id, func.count()).group_by(Task.user_id)).all())
        users = self.session.scalars(select(User).order_by(User.id))
        return [{**user.to_dict(), 'task_count': counts.get(user.id, 0)} for user in users]

    def get_with_tasks(self, user_id, actor):
        user = self._find_owned(user_id, actor)
        return {**user.to_dict(), 'tasks': [task.to_dict() for task in self._tasks_of(user.id)]}

    def list_tasks(self, user_id, actor):
        user = self._find_owned(user_id, actor)
        now = utcnow()
        fields = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')
        result = []
        for task in self._tasks_of(user.id):
            data = task.to_dict()
            result.append({**{field: data[field] for field in fields}, 'overdue': task.is_overdue(now)})
        return result

    def create(self, payload, actor=None):
        data = validators.require_object(payload)
        if not data.get('name'):
            raise ValidationError('Nome é obrigatório')
        if not data.get('email'):
            raise ValidationError('Email é obrigatório')
        if not data.get('password'):
            raise ValidationError('Senha é obrigatória')

        name = validators.name(data['name'])
        email = validators.email(data['email'])
        password = validators.new_password(data['password'], 'Senha deve ter no mínimo 4 caracteres')
        self._ensure_email_free(email)
        role = validators.role(data.get('role', ROLE_USER))
        is_admin = bool(actor and actor.is_admin)
        if not is_admin and (role != ROLE_USER or data.get('active', True) is not True):
            raise ForbiddenError('Só administradores definem role e active')

        user = User(name=name, email=email, role=role,
                    active=validators.active(data.get('active', True)))
        user.set_password(password)
        self.session.add(user)
        self._commit_unique_email()
        logger.info('Usuário %s criado', user.id)
        return user

    def update(self, user_id, payload, actor):
        user = self._find_owned(user_id, actor)
        data = validators.require_object(payload)
        if not actor.is_admin and any(field in data for field in PRIVILEGED_FIELDS):
            raise ForbiddenError('Só administradores alteram role e active')

        changes = {}
        if 'name' in data:
            changes['name'] = validators.name(data['name'])
        if 'email' in data:
            changes['email'] = validators.email(data['email'])
            if changes['email'] != validators.normalize_email(user.email):
                self._ensure_email_free(changes['email'], ignore_id=user.id)
        if 'role' in data:
            changes['role'] = validators.role(data['role'])
        if 'active' in data:
            changes['active'] = validators.active(data['active'])
        password = None
        if 'password' in data:
            password = validators.new_password(data['password'], 'Senha muito curta')
            if not actor.is_admin:
                self._check_current_password(user, data.get('current_password'))

        for field, value in changes.items():
            setattr(user, field, value)
        if password:
            user.set_password(password)
        self._commit_unique_email()
        return user

    def delete(self, user_id):
        user = find_or_404(self.session, User, user_id, NOT_FOUND)
        for task in self._tasks_of(user.id):
            self.session.delete(task)
        self.session.delete(user)
        self.session.commit()
        logger.info('Usuário %s apagado', user_id)

    def _find_owned(self, user_id, actor):
        # Checa o dono antes da existência: quem não é admin não descobre quais ids existem.
        actor.require_owner(user_id)
        return find_or_404(self.session, User, user_id, NOT_FOUND)

    def _tasks_of(self, user_id):
        return self.session.scalars(select(Task).where(Task.user_id == user_id).order_by(Task.id)).all()

    def _ensure_email_free(self, email, ignore_id=None):
        query = select(User.id).where(func.lower(func.trim(User.email)) == email)
        if ignore_id:
            query = query.where(User.id != ignore_id)
        if self.session.scalars(query).first() is not None:
            raise ConflictError(DUPLICATE_EMAIL)

    def _commit_unique_email(self):
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            raise ConflictError(DUPLICATE_EMAIL)

    def _check_current_password(self, user, current):
        if not current:
            raise ValidationError('Senha atual é obrigatória')
        if not user.check_password(validators.text(current, 'Senha atual incorreta')):
            raise ForbiddenError('Senha atual incorreta')
