from collections import Counter
from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    HIGH_PRIORITY_LIMIT, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE, VALID_STATUSES,
)
from utils.errors import ForbiddenError, NotFoundError
from utils.helpers import calculate_percentage, utcnow


class ReportController:
    def __init__(self, session):
        self._session = session

    def summary(self):
        now = utcnow()
        recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        status_counts = Task.count_by_status(self._session)
        priority_counts = Task.count_by_priority(self._session)
        overdue_tasks = Task.list_overdue(self._session, now)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': sum(status_counts.values()),
                'total_users': User.count(self._session),
                'total_categories': Category.count(self._session),
            },
            'tasks_by_status': {status: status_counts.get(status, 0) for status in VALID_STATUSES},
            'tasks_by_priority': {
                label: priority_counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
            },
            'overdue': {
                'count': len(overdue_tasks),
                'tasks': [
                    {
                        'id': task.id,
                        'title': task.title,
                        'due_date': str(task.due_date),
                        'days_overdue': (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            'recent_activity': {
                'tasks_created_last_7_days': Task.count_created_since(self._session, recent_since),
                'tasks_completed_last_7_days': Task.count_completed_since(self._session, recent_since),
            },
            'user_productivity': self._user_productivity(),
        }

    def user_report(self, user_id, actor):
        if not actor.can_manage(user_id):
            raise ForbiddenError('Sem permissão para acessar este relatório')
        user = User.find_by_id(self._session, user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')

        now = utcnow()
        tasks = Task.list_by_user(self._session, user_id)
        status_counts = Counter(task.status for task in tasks)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                **{status: status_counts[status] for status in VALID_STATUSES},
                'overdue': sum(task.is_overdue(now) for task in tasks),
                'high_priority': sum(task.priority <= HIGH_PRIORITY_LIMIT for task in tasks),
                'completion_rate': calculate_percentage(status_counts[STATUS_DONE], len(tasks)),
            },
        }

    def _user_productivity(self):
        totals = Task.count_by_user(self._session)
        completed = Task.count_by_user(self._session, status=STATUS_DONE)
        return [
            {
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': totals.get(user.id, 0),
                'completed_tasks': completed.get(user.id, 0),
                'completion_rate': calculate_percentage(completed.get(user.id, 0), totals.get(user.id, 0)),
            }
            for user in User.list_all(self._session)
        ]
