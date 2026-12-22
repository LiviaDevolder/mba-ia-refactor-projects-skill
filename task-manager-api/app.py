"""Composition root e entry point: `python app.py`."""
import logging
from dataclasses import dataclass

from flask import Flask
from flask_cors import CORS

from config import Settings, load_settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes import ALL_BLUEPRINTS
from services.auth_service import TokenService
from services.notification_service import NotificationService, build_mailer


@dataclass(frozen=True)
class Container:
    tokens: TokenService
    tasks: TaskController
    users: UserController
    categories: CategoryController
    reports: ReportController


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or load_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['SETTINGS'] = settings

    if settings.cors_origins:
        CORS(app, origins=list(settings.cors_origins))
    db.init_app(app)

    tokens = TokenService(settings.secret_key, settings.token_max_age, settings.admin_token)
    notifications = NotificationService(build_mailer(settings))
    app.extensions["container"] = Container(
        tokens=tokens,
        tasks=TaskController(db.session, notifications),
        users=UserController(db.session, tokens),
        categories=CategoryController(db.session),
        reports=ReportController(db.session),
    )

    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    config = load_settings()
    create_app(config).run(host=config.host, port=config.port, debug=config.debug)
