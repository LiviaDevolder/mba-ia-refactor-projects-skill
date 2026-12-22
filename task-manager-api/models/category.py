from database import db
from utils.constants import DEFAULT_COLOR
from utils.dates import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='category')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @classmethod
    def count_all(cls, session):
        return session.execute(db.select(db.func.count(cls.id))).scalar_one()

    @classmethod
    def list_with_task_counts(cls, session):
        from models.task import Task
        count = db.func.count(Task.id)
        rows = session.execute(
            db.select(cls, count).outerjoin(Task, Task.category_id == cls.id).group_by(cls.id).order_by(cls.id)
        ).all()
        return [(category, task_count) for category, task_count in rows]

    def detach_tasks(self, session):
        """Referência opcional: as tasks da categoria ficam sem categoria."""
        from models.task import Task
        session.execute(db.update(Task).where(Task.category_id == self.id).values(category_id=None))
