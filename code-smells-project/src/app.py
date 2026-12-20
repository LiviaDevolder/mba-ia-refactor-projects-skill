"""Composition root: cria o app, carrega config, inicializa banco e registra camadas."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import Settings
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.views.admin_routes import admin_bp
from src.views.pedido_routes import pedido_bp
from src.views.produto_routes import produto_bp
from src.views.relatorio_routes import relatorio_bp
from src.views.system_routes import system_bp
from src.views.usuario_routes import usuario_bp

BLUEPRINTS = (system_bp, produto_bp, usuario_bp, pedido_bp, relatorio_bp, admin_bp)


def create_app(settings=None, notification_service=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    app.config["SETTINGS"] = settings
    app.extensions["notification_service"] = notification_service or NotificationService()

    CORS(app, origins=settings.CORS_ORIGINS)
    database.init_app(app)
    register_error_handlers(app)
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
    return app
