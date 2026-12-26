from datetime import timedelta

from sqlalchemy import func

from src.controllers.base import ensure_owner_or_admin, find_or_404
from src.models import Category, Task, User
from src.utils import constants as c
from src.utils.clock import utcnow


def _rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


class ReportController:
    def __init__(self, session):
        self.session = session

    def _count(self, model, *criteria):
        return self.session.query(func.count(model.id)).filter(*criteria).scalar()

    def _grouped(self, *columns):
        return self.session.query(*columns, func.count()).group_by(*columns).all()

    def summary(self):
        by_status = dict(self._grouped(Task.status))
        by_priority = dict(self._grouped(Task.priority))
        since = utcnow() - timedelta(days=c.RECENT_DAYS)
        overdue = [task for task in self.session.query(Task).filter(Task.due_date.isnot(None)).order_by(Task.id)
                   if task.is_overdue()]
        per_user = {}
        for user_id, status, count in self._grouped(Task.user_id, Task.status):
            per_user.setdefault(user_id, {})[status] = count

        productivity = []
        for user in self.session.query(User).order_by(User.id):
            counts = per_user.get(user.id, {})
            total, completed = sum(counts.values()), counts.get(c.STATUS_DONE, 0)
            productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': _rate(completed, total),
            })

        return {
            'generated_at': str(utcnow()),
            'overview': {
                'total_tasks': self._count(Task),
                'total_users': self._count(User),
                'total_categories': self._count(Category),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in c.STATUSES},
            'tasks_by_priority': {label: by_priority.get(value, 0) for value, label in c.PRIORITY_LABELS.items()},
            'overdue': {
                'count': len(overdue),
                'tasks': [{
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (utcnow() - task.due_date).days,
                } for task in overdue],
            },
            'recent_activity': {
                'tasks_created_last_7_days': self._count(Task, Task.created_at >= since),
                'tasks_completed_last_7_days': self._count(
                    Task, Task.status == c.STATUS_DONE, Task.updated_at >= since),
            },
            'user_productivity': productivity,
        }

    def user(self, user_id, actor):
        ensure_owner_or_admin(actor, user_id)
        user = find_or_404(self.session, User, user_id, 'Usuário não encontrado')
        tasks = self.session.query(Task).filter(Task.user_id == user_id).all()
        statuses = [task.status for task in tasks]
        done = statuses.count(c.STATUS_DONE)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                **{status: statuses.count(status) for status in c.STATUSES},
                'overdue': sum(1 for task in tasks if task.is_overdue()),
                'high_priority': sum(1 for task in tasks
                                     if task.priority is not None and task.priority <= c.HIGH_PRIORITY_LIMIT),
                'completion_rate': _rate(done, len(tasks)),
            },
        }
