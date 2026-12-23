from database import db
from utils.constants import DEFAULT_COLOR, MAX_INTEGER
from utils.helpers import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    @classmethod
    def find_by_id(cls, session, category_id):
        return session.get(cls, category_id) if category_id <= MAX_INTEGER else None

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
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
