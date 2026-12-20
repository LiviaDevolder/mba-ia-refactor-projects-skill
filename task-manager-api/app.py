"""Entry point e composition root da Task Manager API."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import create_category_blueprint
from routes.health_routes import create_health_blueprint
from routes.report_routes import create_report_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config['SETTINGS'] = settings
    app.config['SECRET_KEY'] = settings.SECRET_KEY
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)
    register_error_handlers(app)

    session = db.session
    notification_service = NotificationService(settings)
    token_service = TokenService(settings.SECRET_KEY)

    app.register_blueprint(create_health_blueprint())
    app.register_blueprint(create_task_blueprint(TaskController(session, notification_service)))
    app.register_blueprint(create_user_blueprint(UserController(session, token_service)))
    app.register_blueprint(create_category_blueprint(CategoryController(session)))
    app.register_blueprint(create_report_blueprint(ReportController(session)))

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    application = create_app()
    config = application.config['SETTINGS']
    application.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
