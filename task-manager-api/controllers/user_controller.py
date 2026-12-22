import logging

from controllers.base import get_or_404
from models import Task, User
from utils.constants import DEFAULT_ROLE, PRIVILEGED_USER_FIELDS
from utils.errors import ConflictError, ForbiddenError, UnauthorizedError, ValidationError
from utils.validators import (
    require_json, validate_bool, validate_email, validate_name, validate_password, validate_role,
)

logger = logging.getLogger(__name__)

USER_NOT_FOUND = "Usuário não encontrado"
INVALID_CREDENTIALS = "Credenciais inválidas"


class UserController:
    def __init__(self, session, tokens):
        self.session = session
        self.tokens = tokens

    # ---- leitura ------------------------------------------------------------
    def list(self):
        return [{**user.to_dict(), 'task_count': task_count}
                for user, task_count in User.list_with_task_counts(self.session)]

    @staticmethod
    def _authorize_read(user_id, actor):
        if not actor.can_act_for(user_id):
            raise ForbiddenError('Sem permissão para ver este usuário')

    def get(self, user_id, actor):
        self._authorize_read(user_id, actor)
        user = get_or_404(self.session, User, user_id, USER_NOT_FOUND)
        data = user.to_dict()
        data['tasks'] = [task.to_dict() for task in Task.list_by_user(self.session, user.id)]
        return data

    def tasks(self, user_id, actor):
        self._authorize_read(user_id, actor)
        user = get_or_404(self.session, User, user_id, USER_NOT_FOUND)
        return [task.to_user_task_dict() for task in Task.list_by_user(self.session, user.id)]

    # ---- escrita ------------------------------------------------------------
    def create(self, payload, actor=None):
        data = require_json(payload)
        if not data.get('name'):
            raise ValidationError('Nome é obrigatório')
        if not data.get('email'):
            raise ValidationError('Email é obrigatório')
        if not data.get('password'):
            raise ValidationError('Senha é obrigatória')
        name = validate_name(data['name'])
        email = validate_email(data['email'])
        password = validate_password(data['password'], 'Senha deve ter no mínimo 4 caracteres')
        if User.find_by_email(self.session, email):
            raise ConflictError('Email já cadastrado')
        role = validate_role(data.get('role', DEFAULT_ROLE))
        if role != DEFAULT_ROLE and not (actor and actor.is_admin):
            raise ForbiddenError('Só administradores definem role')

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        self.session.add(user)
        self.session.commit()
        logger.info("Usuário criado: %s", user.id)
        return user.to_dict()

    def update(self, user_id, payload, actor):
        user = get_or_404(self.session, User, user_id, USER_NOT_FOUND)
        data = require_json(payload)
        if not actor.can_act_for(user.id):
            raise ForbiddenError('Sem permissão para alterar este usuário')
        if not actor.is_admin and any(field in data for field in PRIVILEGED_USER_FIELDS):
            raise ForbiddenError('Só administradores alteram role/active')

        if 'name' in data:
            user.name = validate_name(data['name'])
        if 'email' in data:
            email = validate_email(data['email'])
            existing = User.find_by_email(self.session, email)
            if existing and existing.id != user.id:
                raise ConflictError('Email já cadastrado')
            user.email = email
        if 'password' in data:
            current = data.get('current_password')
            if not actor.is_admin and not (isinstance(current, str) and user.check_password(current)):
                raise ForbiddenError('Senha atual incorreta ou ausente (campo current_password)')
            user.set_password(validate_password(data['password'], 'Senha muito curta'))
        if 'role' in data:
            user.role = validate_role(data['role'])
        if 'active' in data:
            user.active = validate_bool(data['active'], 'Campo active inválido')

        self.session.commit()
        return user.to_dict()

    def delete(self, user_id):
        user = get_or_404(self.session, User, user_id, USER_NOT_FOUND)
        self.session.delete(user)  # cascade do relacionamento apaga as tasks na mesma transação
        self.session.commit()
        logger.info("Usuário deletado: %s", user_id)

    # ---- autenticação -------------------------------------------------------
    def login(self, payload):
        data = require_json(payload)
        email, password = data.get('email'), data.get('password')
        if not email or not password or not isinstance(email, str) or not isinstance(password, str):
            raise ValidationError('Email e senha são obrigatórios')
        user = User.find_by_email(self.session, email.strip())
        if not user or not user.check_password(password):
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self.tokens.issue(user.id),
        }

    def authenticated_user(self, token):
        """Usuário dono de um token válido; inexistente → 401, inativo → 403."""
        user = self.session.get(User, self.tokens.verify(token))
        if user is None:
            raise UnauthorizedError('Token inválido ou expirado')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return user
