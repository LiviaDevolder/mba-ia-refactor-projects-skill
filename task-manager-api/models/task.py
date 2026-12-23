from sqlalchemy.orm import joinedload

from database import db
from utils.constants import (
    DEFAULT_PRIORITY, FINAL_STATUSES, MAX_INTEGER, STATUS_DONE, STATUS_PENDING,
)
from utils.helpers import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    # Ao apagar uma categoria, o ORM anula category_id das tasks na mesma transação.
    category = db.relationship('Category', backref='tasks')

    @classmethod
    def find_by_id(cls, session, task_id):
        return session.get(cls, task_id) if task_id <= MAX_INTEGER else None

    @classmethod
    def list_with_relations(cls, session, user_id=None):
        query = db.select(cls).options(joinedload(cls.user), joinedload(cls.category))
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return session.scalars(query.order_by(cls.id)).all()

    @classmethod
    def list_by_user(cls, session, user_id):
        return session.scalars(db.select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def list_overdue(cls, session, now):
        return session.scalars(db.select(cls).where(cls._overdue_at(now)).order_by(cls.id)).all()

    @classmethod
    def search(cls, session, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return session.scalars(query.order_by(cls.id)).all()

    @classmethod
    def count_overdue(cls, session, now):
        return session.scalar(db.select(db.func.count(cls.id)).where(cls._overdue_at(now)))

    @classmethod
    def count_created_since(cls, session, since):
        return session.scalar(db.select(db.func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_completed_since(cls, session, since):
        return session.scalar(db.select(db.func.count(cls.id)).where(
            cls.status == STATUS_DONE, cls.updated_at >= since))

    @classmethod
    def count_by_status(cls, session):
        return cls._count_by(session, cls.status)

    @classmethod
    def count_by_priority(cls, session):
        return cls._count_by(session, cls.priority)

    @classmethod
    def count_by_category(cls, session):
        return cls._count_by(session, cls.category_id)

    @classmethod
    def count_by_user(cls, session, status=None):
        return cls._count_by(session, cls.user_id, status)

    @classmethod
    def delete_by_user(cls, session, user_id):
        session.execute(db.delete(cls).where(cls.user_id == user_id))

    @classmethod
    def _count_by(cls, session, column, status=None):
        query = db.select(column, db.func.count(cls.id)).group_by(column)
        if status:
            query = query.where(cls.status == status)
        return {key: total for key, total in session.execute(query)}

    @classmethod
    def _overdue_at(cls, now):
        """Versão SQL de is_overdue()."""
        return db.and_(cls.due_date < now, cls.status.not_in(FINAL_STATUSES))

    def is_overdue(self, now=None):
        return bool(
            self.due_date
            and self.due_date < (now or utcnow())
            and self.status not in FINAL_STATUSES
        )

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }
