"""Composition root: cria o app, carrega a configuração e injeta dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database
from src.config import Settings
from src.container import Container
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.views import ALL_BLUEPRINTS


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    app.config["SETTINGS"] = settings

    CORS(app, origins=settings.CORS_ORIGINS)
    database.init_app(app)
    register_error_handlers(app)

    app.extensions["container"] = Container(settings, database.get_db, NotificationService())
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    return app
