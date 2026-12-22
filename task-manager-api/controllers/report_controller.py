from datetime import timedelta

from controllers.base import get_or_404
from models import Category, Task, User
from utils.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, VALID_STATUSES
from utils.dates import utcnow
from utils.errors import ForbiddenError


def _rate(part, total):
    return round(part / total * 100, 2) if total > 0 else 0


class ReportController:
    def __init__(self, session):
        self.session = session

    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_priority = Task.count_by_priority(self.session)
        overdue = Task.overdue(self.session, now)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': Task.count_all(self.session),
                'total_users': User.count_all(self.session),
                'total_categories': Category.count_all(self.session),
            },
            'tasks_by_status': Task.count_by_status(self.session),
            'tasks_by_priority': {label: by_priority.get(p, 0) for p, label in PRIORITY_LABELS.items()},
            'overdue': {
                'count': len(overdue),
                'tasks': [{'id': task.id, 'title': task.title, 'due_date': str(task.due_date),
                           'days_overdue': (now - task.due_date).days} for task in overdue],
            },
            'recent_activity': {
                'tasks_created_last_7_days': Task.count_created_since(self.session, since),
                'tasks_completed_last_7_days': Task.count_done_since(self.session, since),
            },
            'user_productivity': [
                {'user_id': user.id, 'user_name': user.name, 'total_tasks': total,
                 'completed_tasks': int(completed), 'completion_rate': _rate(int(completed), total)}
                for user, total, completed in Task.productivity_by_user(self.session)
            ],
        }

    def user_report(self, user_id, actor):
        user = get_or_404(self.session, User, user_id, "Usuário não encontrado")
        if not actor.can_act_for(user.id):
            raise ForbiddenError("Sem permissão para ver o relatório deste usuário")
        tasks = Task.list_by_user(self.session, user.id)
        now = utcnow()
        counts = {status: sum(1 for task in tasks if task.status == status) for status in VALID_STATUSES}
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                **counts,
                'overdue': sum(1 for task in tasks if task.is_overdue(now)),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': _rate(counts['done'], len(tasks)),
            },
        }
