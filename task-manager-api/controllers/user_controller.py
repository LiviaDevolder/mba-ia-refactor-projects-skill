import logging

from database import db
from models import Task, User
from utils.dates import format_date, utcnow
from utils.errors import ConflictError, NotFoundError
from utils.validators import validate_new_user, validate_role, validate_user_update

logger = logging.getLogger(__name__)


class UserController:
    def __init__(self, session):
        self.session = session

    def list_users(self):
        users = self.session.execute(db.select(User).order_by(User.id)).scalars().all()
        task_counts = dict(
            self.session.execute(db.select(Task.user_id, db.func.count()).group_by(Task.user_id)).all()
        )
        result = []
        for user in users:
            data = user.to_dict()
            data["task_count"] = task_counts.get(user.id, 0)
            result.append(data)
        return result

    def get_user(self, user_id):
        user = self.get_or_404(user_id)
        data = user.to_dict()
        data["tasks"] = [task.to_dict() for task in self._tasks_of(user_id)]
        return data

    def list_user_tasks(self, user_id):
        self.get_or_404(user_id)
        now = utcnow()
        return [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "status": task.status,
                "priority": task.priority,
                "created_at": str(task.created_at),
                "due_date": format_date(task.due_date),
                "overdue": task.is_overdue(now),
            }
            for task in self._tasks_of(user_id)
        ]

    def create(self, payload):
        data = validate_new_user(payload)
        if self._find_by_email(data["email"]):
            raise ConflictError("Email já cadastrado")
        validate_role(data["role"])

        user = User(name=data["name"], email=data["email"], role=data["role"])
        user.set_password(data["password"])
        self.session.add(user)
        self.session.commit()
        logger.info("Usuário criado: %s", user.id)
        return user.to_dict()

    def update(self, user_id, payload):
        user = self.get_or_404(user_id)
        data = validate_user_update(payload)
        if "email" in data:
            existing = self._find_by_email(data["email"])
            if existing and existing.id != user_id:
                raise ConflictError("Email já cadastrado")
        password = data.pop("password", None)
        for field, value in data.items():
            setattr(user, field, value)
        if password is not None:
            user.set_password(password)
        self.session.commit()
        return user.to_dict()

    def delete(self, user_id):
        user = self.get_or_404(user_id)
        # tasks do usuário são removidas pelo cascade do relacionamento, na mesma transação
        self.session.delete(user)
        self.session.commit()
        logger.info("Usuário deletado: %s", user_id)

    def get_or_404(self, user_id):
        user = self.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")
        return user

    def _find_by_email(self, email):
        return self.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none()

    def _tasks_of(self, user_id):
        return self.session.execute(
            db.select(Task).where(Task.user_id == user_id).order_by(Task.id)
        ).scalars().all()
