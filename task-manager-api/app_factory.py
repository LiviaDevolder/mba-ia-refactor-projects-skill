"""Composition root: cria o app, instancia e injeta as dependências."""
from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.auth import Auth
from middlewares.error_handler import register_error_handlers
from routes.category_routes import create_category_blueprint
from routes.health_routes import health_bp
from routes.report_routes import create_report_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.notification_service import NotificationService


def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    app.config.update(
        SETTINGS=settings,
        SECRET_KEY=settings.SECRET_KEY,
        SQLALCHEMY_DATABASE_URI=settings.DATABASE_URL,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=settings.MAX_CONTENT_LENGTH,
    )
    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    notifier = NotificationService(settings.SMTP_HOST, settings.SMTP_PORT,
                                   settings.SMTP_USER, settings.SMTP_PASSWORD)
    auth_controller = AuthController(db.session, settings.SECRET_KEY,
                                     settings.TOKEN_MAX_AGE, settings.ADMIN_TOKEN)
    auth = Auth(auth_controller)

    app.register_blueprint(health_bp)
    app.register_blueprint(create_task_blueprint(TaskController(db.session, notifier), auth))
    app.register_blueprint(create_user_blueprint(UserController(db.session), auth_controller, auth))
    app.register_blueprint(create_report_blueprint(ReportController(db.session), auth))
    app.register_blueprint(create_category_blueprint(CategoryController(db.session), auth))
    register_error_handlers(app, db.session)

    with app.app_context():
        db.create_all()
    return app
