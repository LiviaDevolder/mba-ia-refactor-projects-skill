from database import db
from utils.constants import DEFAULT_PRIORITY, DEFAULT_STATUS, FINAL_STATUSES, STATUS_DONE, VALID_STATUSES
from utils.dates import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', back_populates='tasks')
    category = db.relationship('Category', back_populates='tasks')

    # ---- regras da entidade -------------------------------------------------
    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in FINAL_STATUSES)

    # ---- serialização -------------------------------------------------------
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

    def to_detail_dict(self, now=None):
        data = self.to_dict()
        data['overdue'] = self.is_overdue(now)
        return data

    def to_list_dict(self, now=None):
        data = self.to_detail_dict(now)
        data['user_name'] = self.user.name if self.user else None
        data['category_name'] = self.category.name if self.category else None
        return data

    def to_user_task_dict(self, now=None):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(now),
        }

    # ---- acesso a dados -----------------------------------------------------
    @classmethod
    def list_with_relations(cls, session):
        stmt = db.select(cls).options(db.joinedload(cls.user), db.joinedload(cls.category)).order_by(cls.id)
        return session.execute(stmt).scalars().all()

    @classmethod
    def list_by_user(cls, session, user_id):
        return session.execute(db.select(cls).where(cls.user_id == user_id).order_by(cls.id)).scalars().all()

    @classmethod
    def search(cls, session, text=None, status=None, priority=None, user_id=None):
        stmt = db.select(cls)
        if text:
            stmt = stmt.where(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return session.execute(stmt.order_by(cls.id)).scalars().all()

    @classmethod
    def count_all(cls, session):
        return session.execute(db.select(db.func.count(cls.id))).scalar_one()

    @classmethod
    def count_by_status(cls, session):
        rows = session.execute(db.select(cls.status, db.func.count(cls.id)).group_by(cls.status)).all()
        counts = dict(rows)
        return {status: counts.get(status, 0) for status in VALID_STATUSES}

    @classmethod
    def count_by_priority(cls, session):
        return dict(session.execute(db.select(cls.priority, db.func.count(cls.id)).group_by(cls.priority)).all())

    @classmethod
    def overdue(cls, session, now):
        stmt = db.select(cls).where(
            cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(FINAL_STATUSES)
        ).order_by(cls.id)
        return session.execute(stmt).scalars().all()

    @classmethod
    def count_created_since(cls, session, since):
        return session.execute(db.select(db.func.count(cls.id)).where(cls.created_at >= since)).scalar_one()

    @classmethod
    def count_done_since(cls, session, since):
        stmt = db.select(db.func.count(cls.id)).where(cls.status == STATUS_DONE, cls.updated_at >= since)
        return session.execute(stmt).scalar_one()

    @classmethod
    def productivity_by_user(cls, session):
        """[(user, total, concluídas)] para todos os usuários, numa única query."""
        from models.user import User
        done = db.func.sum(db.case((cls.status == STATUS_DONE, 1), else_=0))
        stmt = (db.select(User, db.func.count(cls.id), db.func.coalesce(done, 0))
                .outerjoin(cls, cls.user_id == User.id).group_by(User.id).order_by(User.id))
        return session.execute(stmt).all()
