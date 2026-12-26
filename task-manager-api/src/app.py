"""Composition root: cria o app, instancia e injeta as dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.auth_controller import AuthController
from src.controllers.category_controller import CategoryController
from src.controllers.report_controller import ReportController
from src.controllers.task_controller import TaskController
from src.controllers.user_controller import UserController
from src.database import db, init_database
from src.middlewares.auth import AuthGuard
from src.middlewares.error_handler import register_error_handlers
from src.routes.auth_routes import create_auth_blueprint
from src.routes.category_routes import create_category_blueprint
from src.routes.health_routes import create_health_blueprint
from src.routes.report_routes import create_report_blueprint
from src.routes.task_routes import create_task_blueprint
from src.routes.user_routes import create_user_blueprint


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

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
    init_database(app)

    auth = AuthController(db.session, settings)
    guard = AuthGuard(auth)
    for blueprint in (
        create_health_blueprint(),
        create_auth_blueprint(auth),
        create_task_blueprint(TaskController(db.session), guard),
        create_user_blueprint(UserController(db.session), guard),
        create_category_blueprint(CategoryController(db.session), guard),
        create_report_blueprint(ReportController(db.session), guard),
    ):
        app.register_blueprint(blueprint)
    register_error_handlers(app, db.session)
    return app
