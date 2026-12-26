from datetime import timedelta

from sqlalchemy import func, select

from controllers.common import find_or_404
from models.category import Category
from models.task import Task
from models.user import User
from utils.clock import percentage, utcnow
from utils.constants import (HIGH_PRIORITY_LIMIT, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE,
                             VALID_STATUSES)


class ReportController:
    def __init__(self, session):
        self.session = session

    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_status = self._count_by(Task.status)
        by_priority = self._count_by(Task.priority)
        overdue = [{
            'id': task.id,
            'title': task.title,
            'due_date': str(task.due_date),
            'days_overdue': (now - task.due_date).days,
        } for task in self.session.scalars(select(Task).where(Task.due_date < now).order_by(Task.id))
            if task.is_overdue(now)]

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self._count(Task),
                'total_users': self._count(User),
                'total_categories': self._count(Category),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in VALID_STATUSES},
            'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
            'overdue': {'count': len(overdue), 'tasks': overdue},
            'recent_activity': {
                'tasks_created_last_7_days': self._count(Task, Task.created_at >= since),
                'tasks_completed_last_7_days': self._count(
                    Task, Task.status == STATUS_DONE, Task.updated_at >= since),
            },
            'user_productivity': self._productivity(),
        }

    def user_report(self, user_id, actor):
        actor.require_owner(user_id)
        user = find_or_404(self.session, User, user_id, 'Usuário não encontrado')
        tasks = self.session.scalars(select(Task).where(Task.user_id == user.id)).all()
        now = utcnow()
        statistics = {status: sum(task.status == status for task in tasks) for status in VALID_STATUSES}
        statistics.update(
            total_tasks=len(tasks),
            overdue=sum(task.is_overdue(now) for task in tasks),
            high_priority=sum(task.priority <= HIGH_PRIORITY_LIMIT for task in tasks),
            completion_rate=percentage(statistics[STATUS_DONE], len(tasks)))
        return {'user': {'id': user.id, 'name': user.name, 'email': user.email}, 'statistics': statistics}

    def _productivity(self):
        totals = self._count_by(Task.user_id)
        done = dict(self.session.execute(
            select(Task.user_id, func.count()).where(Task.status == STATUS_DONE).group_by(Task.user_id)).all())
        return [{
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': totals.get(user.id, 0),
            'completed_tasks': done.get(user.id, 0),
            'completion_rate': percentage(done.get(user.id, 0), totals.get(user.id, 0)),
        } for user in self.session.scalars(select(User).order_by(User.id))]

    def _count(self, model, *conditions):
        return self.session.scalar(select(func.count(model.id)).where(*conditions))

    def _count_by(self, column):
        return dict(self.session.execute(select(column, func.count()).group_by(column)).all())
