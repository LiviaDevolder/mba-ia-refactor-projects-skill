import logging

from sqlalchemy.orm import joinedload

from database import db
from models import Category, Task, User
from utils.constants import FINAL_STATUSES, VALID_STATUSES
from utils.dates import utcnow
from utils.errors import NotFoundError
from utils.formatting import calculate_percentage
from utils.validators import validate_task_payload

logger = logging.getLogger(__name__)


class TaskController:
    def __init__(self, session, notifications):
        self.session = session
        self.notifications = notifications

    # ---------- leitura ----------

    def list_tasks(self):
        tasks = self.session.execute(
            db.select(Task).options(joinedload(Task.user), joinedload(Task.category)).order_by(Task.id)
        ).scalars().all()
        now = utcnow()
        result = []
        for task in tasks:
            data = task.to_dict()
            data["overdue"] = task.is_overdue(now)
            data["user_name"] = task.user.name if task.user else None
            data["category_name"] = task.category.name if task.category else None
            result.append(data)
        return result

    def get_task(self, task_id):
        task = self._get_or_404(task_id)
        data = task.to_dict()
        data["overdue"] = task.is_overdue()
        return data

    def search(self, query, status, priority, user_id):
        stmt = db.select(Task)
        if query:
            pattern = f"%{query}%"
            stmt = stmt.where(db.or_(Task.title.like(pattern), Task.description.like(pattern)))
        if status:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)
        return [task.to_dict() for task in self.session.execute(stmt.order_by(Task.id)).scalars()]

    def stats(self):
        counts = dict(self.session.execute(db.select(Task.status, db.func.count()).group_by(Task.status)).all())
        total = sum(counts.values())
        overdue = self.session.scalar(
            db.select(db.func.count()).select_from(Task).where(
                Task.due_date.is_not(None), Task.due_date < utcnow(), Task.status.not_in(FINAL_STATUSES)
            )
        )
        stats = {status: counts.get(status, 0) for status in VALID_STATUSES}
        stats.update({
            "total": total,
            "overdue": overdue,
            "completion_rate": calculate_percentage(counts.get("done", 0), total),
        })
        return stats

    # ---------- escrita ----------

    def create(self, payload):
        data = validate_task_payload(payload, partial=False)
        user = self._ensure_references(data)
        task = Task(**data)
        self.session.add(task)
        self.session.commit()
        logger.info("Task criada: %s", task.id)
        if user:
            self.notifications.notify_task_assigned(user, task)
        return task.to_dict()

    def update(self, task_id, payload):
        task = self._get_or_404(task_id)
        data = validate_task_payload(payload, partial=True)
        previous_user_id = task.user_id
        user = self._ensure_references(data)
        for field, value in data.items():
            setattr(task, field, value)
        task.updated_at = utcnow()
        self.session.commit()
        logger.info("Task atualizada: %s", task.id)
        if user and user.id != previous_user_id:
            self.notifications.notify_task_assigned(user, task)
        return task.to_dict()

    def delete(self, task_id):
        task = self._get_or_404(task_id)
        self.session.delete(task)
        self.session.commit()
        logger.info("Task deletada: %s", task_id)

    # ---------- auxiliares ----------

    def _get_or_404(self, task_id):
        task = self.session.get(Task, task_id)
        if not task:
            raise NotFoundError("Task não encontrada")
        return task

    def _ensure_references(self, data):
        user = None
        if data.get("user_id"):
            user = self.session.get(User, data["user_id"])
            if not user:
                raise NotFoundError("Usuário não encontrado")
        if data.get("category_id") and not self.session.get(Category, data["category_id"]):
            raise NotFoundError("Categoria não encontrada")
        return user
