import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event, text

logger = logging.getLogger(__name__)

db = SQLAlchemy()

# Bancos criados sem FKs impostas podem ter referências para registros inexistentes.
ORPHAN_CLEANUP = (
    'UPDATE tasks SET user_id = NULL WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users)',
    'UPDATE tasks SET category_id = NULL '
    'WHERE category_id IS NOT NULL AND category_id NOT IN (SELECT id FROM categories)',
)


def _enable_foreign_keys(connection, _record):
    connection.execute('PRAGMA foreign_keys = ON')


def init_database(app):
    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == 'sqlite':
            event.listen(db.engine, 'connect', _enable_foreign_keys)
        db.create_all()
        with db.engine.begin() as connection:
            for statement in ORPHAN_CLEANUP:
                fixed = connection.execute(text(statement)).rowcount
                if fixed:
                    logger.warning('%s referência(s) órfã(s) anulada(s)', fixed)
