from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.constants import DEFAULT_ROLE, MAX_INTEGER, ROLE_ADMIN
from utils.helpers import utcnow


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    @classmethod
    def find_by_id(cls, session, user_id):
        return session.get(cls, user_id) if user_id <= MAX_INTEGER else None

    @classmethod
    def find_by_email(cls, session, email):
        return session.scalars(db.select(cls).where(db.func.lower(cls.email) == email)).first()

    @classmethod
    def list_all(cls, session):
        return session.scalars(db.select(cls).order_by(cls.id)).all()

    @classmethod
    def count(cls, session):
        return session.scalar(db.select(db.func.count(cls.id)))

    def to_dict(self):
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
