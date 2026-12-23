"""Composition root: cria a aplicação e injeta as dependências de cada camada."""
import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  (registra as tabelas no metadata antes do create_all)
from config.settings import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.auth import Authenticator
from middlewares.error_handler import register_error_handlers
from routes.auth_routes import create_auth_blueprint
from routes.category_routes import create_category_blueprint
from routes.report_routes import create_report_blueprint
from routes.system_routes import create_system_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.token_service import TokenService


def create_app(settings=None):
    settings = settings or Settings.from_env()

    app = Flask(__name__)
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    db.init_app(app)
    if settings.cors_origins:
        CORS(app, origins=list(settings.cors_origins))

    tokens = TokenService(settings.secret_key, settings.token_max_age)
    auth = Authenticator(db.session, tokens, settings.admin_token)
    app.register_blueprint(create_system_blueprint())
    app.register_blueprint(create_auth_blueprint(AuthController(db.session, tokens)))
    app.register_blueprint(create_task_blueprint(TaskController(db.session), auth))
    app.register_blueprint(create_user_blueprint(UserController(db.session), auth))
    app.register_blueprint(create_category_blueprint(CategoryController(db.session), auth))
    app.register_blueprint(create_report_blueprint(ReportController(db.session), auth))
    register_error_handlers(app)

    with app.app_context():
        db.create_all()
    return app


def main():
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    create_app(settings).run(host=settings.host, port=settings.port, debug=settings.debug)


if __name__ == '__main__':
    main()
