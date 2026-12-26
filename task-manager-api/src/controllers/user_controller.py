import logging

from sqlalchemy import delete, func
from sqlalchemy.exc import IntegrityError

from src.controllers.base import ACCESS_DENIED, ensure_owner_or_admin, find_or_404
from src.models import Task, User
from src.utils import constants as c
from src.utils import validators
from src.utils.errors import ConflictError, ForbiddenError, ValidationError

logger = logging.getLogger(__name__)

NOT_FOUND = 'Usuário não encontrado'


class UserController:
    def __init__(self, session):
        self.session = session

    def _find(self, user_id, actor):
        ensure_owner_or_admin(actor, user_id)  # antes da busca: não revela quais ids existem
        return find_or_404(self.session, User, user_id, NOT_FOUND)

    def _tasks_of(self, user_id):
        return self.session.query(Task).filter(Task.user_id == user_id).order_by(Task.id).all()

    def list(self):
        counts = dict(self.session.query(Task.user_id, func.count()).group_by(Task.user_id).all())
        users = self.session.query(User).order_by(User.id).all()
        return [{**user.to_dict(), 'task_count': counts.get(user.id, 0)} for user in users]

    def get(self, user_id, actor):
        user = self._find(user_id, actor)
        return {**user.to_dict(), 'tasks': [task.to_dict() for task in self._tasks_of(user_id)]}

    def tasks(self, user_id, actor):
        self._find(user_id, actor)
        fields = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')
        return [{**{name: task.to_dict()[name] for name in fields}, 'overdue': task.is_overdue()}
                for task in self._tasks_of(user_id)]

    def create(self, payload, actor=None):
        data = validators.require_object(payload)
        name = validators.user_name(data.get('name'))
        if not data.get('email'):
            raise ValidationError('Email é obrigatório')
        if not data.get('password'):
            raise ValidationError('Senha é obrigatória')
        email = validators.email(data['email'])
        password = validators.password(data['password'], 'Senha deve ter no mínimo 4 caracteres')
        self._ensure_email_available(email)
        role = validators.role(data.get('role', c.ROLE_USER))
        if role != c.ROLE_USER and not (actor and actor.is_admin):
            raise ForbiddenError(ACCESS_DENIED)

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        self.session.add(user)
        self._commit_unique_email(email)
        logger.info('Usuário %s criado', user.id)
        return user.to_dict()

    def update(self, user_id, payload, actor):
        user = self._find(user_id, actor)
        data = validators.require_object(payload)
        if not actor.is_admin and any(field in data for field in c.PRIVILEGED_FIELDS):
            raise ForbiddenError(ACCESS_DENIED)

        fields = {}
        if 'name' in data:
            fields['name'] = validators.user_name(data['name'])
        # Reenviar o próprio e-mail não muda nada (há bancos antigos com e-mails que só diferem na caixa).
        if 'email' in data and not self._same_email(data['email'], user.email):
            fields['email'] = validators.email(data['email'])
            self._ensure_email_available(fields['email'], ignore_id=user_id)
        if 'role' in data:
            fields['role'] = validators.role(data['role'])
        if 'active' in data:
            fields['active'] = validators.active(data['active'])
        password = None
        if 'password' in data:
            password = validators.password(data['password'], 'Senha muito curta')
            if not actor.is_admin:
                self._check_current_password(user, data.get('current_password'))

        for name, value in fields.items():
            setattr(user, name, value)
        if password:
            user.set_password(password)
        self._commit_unique_email(fields.get('email'), ignore_id=user_id)
        return user.to_dict()

    def delete(self, user_id, actor):
        self._find(user_id, actor)
        # Uma única transação. O primeiro DELETE obtém o lock de escrita, então nenhuma
        # task nova entra entre a remoção das tasks e a do usuário.
        self.session.execute(delete(Task).where(Task.user_id == user_id))
        self.session.execute(delete(User).where(User.id == user_id))
        self.session.commit()
        logger.info('Usuário %s deletado', user_id)

    @staticmethod
    def _same_email(value, stored):
        return isinstance(value, str) and validators.normalize_email(value) == validators.normalize_email(stored)

    def _commit_unique_email(self, email, ignore_id=None):
        """Uma corrida pelo mesmo e-mail responde como a checagem comum."""
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            if email:
                self._ensure_email_available(email, ignore_id)
            raise

    def _ensure_email_available(self, email, ignore_id=None):
        query = self.session.query(User.id).filter(func.lower(User.email) == email)
        if ignore_id is not None:
            query = query.filter(User.id != ignore_id)
        if query.first():
            raise ConflictError('Email já cadastrado')

    @staticmethod
    def _check_current_password(user, current):
        if not current:
            raise ValidationError('Senha atual é obrigatória')
        current = validators.text(current, c.MAX_STORED_CREDENTIAL_LENGTH, 'Senha inválida')
        if not user.check_password(current):
            raise ForbiddenError('Senha atual incorreta')
