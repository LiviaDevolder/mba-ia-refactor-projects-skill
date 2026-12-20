from datetime import timedelta

from sqlalchemy import case, func

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    FINAL_STATUSES, HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE, VALID_STATUSES,
)
from utils.errors import NotFoundError
from utils.time import utcnow


def _completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


class ReportController:
    def __init__(self, session):
        self.session = session

    def _count_by(self, column):
        return dict(self.session.query(column, func.count(Task.id)).group_by(column).all())

    def summary(self):
        now = utcnow()
        by_status = self._count_by(Task.status)
        by_priority = self._count_by(Task.priority)

        overdue_tasks = (Task.query
                         .filter(Task.due_date.isnot(None), Task.due_date < now,
                                 Task.status.notin_(FINAL_STATUSES))
                         .order_by(Task.id).all())
        overdue_list = [{
            'id': task.id,
            'title': task.title,
            'due_date': str(task.due_date),
            'days_overdue': (now - task.due_date).days,
        } for task in overdue_tasks]

        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        recent_created = Task.query.filter(Task.created_at >= since).count()
        recent_done = Task.query.filter(Task.status == STATUS_DONE, Task.updated_at >= since).count()

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': sum(by_status.values()),
                'total_users': User.query.count(),
                'total_categories': Category.query.count(),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in VALID_STATUSES},
            'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
            'overdue': {'count': len(overdue_list), 'tasks': overdue_list},
            'recent_activity': {
                'tasks_created_last_7_days': recent_created,
                'tasks_completed_last_7_days': recent_done,
            },
            'user_productivity': self._user_productivity(),
        }

    def _user_productivity(self):
        rows = self.session.query(
            Task.user_id,
            func.count(Task.id),
            func.sum(case((Task.status == STATUS_DONE, 1), else_=0)),
        ).group_by(Task.user_id).all()
        per_user = {user_id: (total, int(done or 0)) for user_id, total, done in rows}
        stats = []
        for user in User.query.order_by(User.id).all():
            total, done = per_user.get(user.id, (0, 0))
            stats.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': done,
                'completion_rate': _completion_rate(done, total),
            })
        return stats

    def user_report(self, user_id):
        user = self.session.get(User, user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        tasks = Task.query.filter_by(user_id=user_id).all()
        now = utcnow()
        counts = {status: 0 for status in VALID_STATUSES}
        for task in tasks:
            if task.status in counts:
                counts[task.status] += 1
        total = len(tasks)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': counts[STATUS_DONE],
                'pending': counts['pending'],
                'in_progress': counts['in_progress'],
                'cancelled': counts['cancelled'],
                'overdue': sum(1 for task in tasks if task.is_overdue(now)),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': _completion_rate(counts[STATUS_DONE], total),
            },
        }
