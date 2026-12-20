"""Entry point e composition root da Task Manager API."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.health_routes import health_bp
from routes.report_routes import report_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.auth_service import AuthService
from services.notification_service import NotificationService


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(
        SETTINGS=settings,
        SECRET_KEY=settings.SECRET_KEY,
        SQLALCHEMY_DATABASE_URI=settings.DATABASE_URL,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    # Dependências instanciadas uma vez e injetadas nos controllers.
    auth_service = AuthService(settings.SECRET_KEY, settings.AUTH_TOKEN_MAX_AGE)
    notifications = NotificationService.from_settings(settings)
    app.extensions["task_manager"] = {
        "tasks": TaskController(db.session, notifications),
        "users": UserController(db.session),
        "categories": CategoryController(db.session),
        "reports": ReportController(db.session),
        "auth": AuthController(db.session, auth_service, settings.ADMIN_TOKEN),
    }

    for blueprint in (health_bp, task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    application = create_app()
    current = application.config["SETTINGS"]
    application.run(host=current.HOST, port=current.PORT, debug=current.DEBUG)
