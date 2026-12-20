from datetime import timedelta

from database import db
from models import Category, Task, User
from utils.constants import (
    FINAL_STATUSES,
    HIGH_PRIORITY_MAX,
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    STATUS_DONE,
    VALID_STATUSES,
)
from utils.dates import utcnow
from utils.errors import NotFoundError
from utils.formatting import calculate_percentage


class ReportController:
    def __init__(self, session):
        self.session = session

    def summary(self):
        now = utcnow()
        by_status = self._count_by(Task.status)
        by_priority = self._count_by(Task.priority)

        overdue_tasks = self.session.execute(
            db.select(Task)
            .where(Task.due_date.is_not(None), Task.due_date < now, Task.status.not_in(FINAL_STATUSES))
            .order_by(Task.id)
        ).scalars().all()

        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        recent_created = self._count(Task.created_at >= since)
        recent_done = self._count(Task.status == STATUS_DONE, Task.updated_at >= since)

        return {
            "generated_at": str(now),
            "overview": {
                "total_tasks": sum(by_status.values()),
                "total_users": self.session.scalar(db.select(db.func.count()).select_from(User)),
                "total_categories": self.session.scalar(db.select(db.func.count()).select_from(Category)),
            },
            "tasks_by_status": {status: by_status.get(status, 0) for status in VALID_STATUSES},
            "tasks_by_priority": {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
            "overdue": {
                "count": len(overdue_tasks),
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "due_date": str(task.due_date),
                        "days_overdue": (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            "recent_activity": {
                "tasks_created_last_7_days": recent_created,
                "tasks_completed_last_7_days": recent_done,
            },
            "user_productivity": self._user_productivity(),
        }

    def user_report(self, user_id):
        user = self.session.get(User, user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")
        tasks = self.session.execute(db.select(Task).where(Task.user_id == user_id)).scalars().all()

        now = utcnow()
        by_status = {status: 0 for status in VALID_STATUSES}
        for task in tasks:
            if task.status in by_status:
                by_status[task.status] += 1
        total = len(tasks)
        return {
            "user": {"id": user.id, "name": user.name, "email": user.email},
            "statistics": {
                "total_tasks": total,
                **by_status,
                "overdue": sum(1 for task in tasks if task.is_overdue(now)),
                "high_priority": sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                "completion_rate": calculate_percentage(by_status[STATUS_DONE], total),
            },
        }

    def _user_productivity(self):
        users = self.session.execute(db.select(User).order_by(User.id)).scalars().all()
        rows = self.session.execute(
            db.select(
                Task.user_id,
                db.func.count(),
                db.func.sum(db.case((Task.status == STATUS_DONE, 1), else_=0)),
            ).group_by(Task.user_id)
        ).all()
        totals = {user_id: (total, int(done or 0)) for user_id, total, done in rows}
        result = []
        for user in users:
            total, completed = totals.get(user.id, (0, 0))
            result.append({
                "user_id": user.id,
                "user_name": user.name,
                "total_tasks": total,
                "completed_tasks": completed,
                "completion_rate": calculate_percentage(completed, total),
            })
        return result

    def _count_by(self, column):
        return dict(self.session.execute(db.select(column, db.func.count()).group_by(column)).all())

    def _count(self, *conditions):
        return self.session.scalar(db.select(db.func.count()).select_from(Task).where(*conditions))
