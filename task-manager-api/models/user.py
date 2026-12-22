from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.constants import DEFAULT_ROLE, ROLE_ADMIN
from utils.dates import utcnow


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    # as tasks pertencem ao usuário: são apagadas junto, na mesma transação
    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')

    def to_dict(self):
        """Serialização pública: nunca inclui o hash de senha."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)

    def is_admin(self):
        return self.role == ROLE_ADMIN

    @classmethod
    def find_by_email(cls, session, email):
        return session.execute(db.select(cls).where(db.func.lower(cls.email) == email.lower())).scalar_one_or_none()

    @classmethod
    def count_all(cls, session):
        return session.execute(db.select(db.func.count(cls.id))).scalar_one()

    @classmethod
    def list_with_task_counts(cls, session):
        from models.task import Task
        count = db.func.count(Task.id)
        rows = session.execute(
            db.select(cls, count).outerjoin(Task, Task.user_id == cls.id).group_by(cls.id).order_by(cls.id)
        ).all()
        return [(user, task_count) for user, task_count in rows]
