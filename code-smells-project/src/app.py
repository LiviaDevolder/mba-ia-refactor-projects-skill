"""Composition root: cria o app, a configuração, o banco e injeta as dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config import Settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.database import Database
from src.middlewares.auth import Auth
from src.middlewares.error_handler import register_error_handlers
from src.models import PedidoModel, ProdutoModel, RelatorioModel, SistemaModel, UsuarioModel
from src.seed import seed
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views.pedido_routes import create_pedido_blueprint
from src.views.produto_routes import create_produto_blueprint
from src.views.relatorio_routes import create_relatorio_blueprint
from src.views.sistema_routes import create_sistema_blueprint
from src.views.usuario_routes import create_usuario_blueprint


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["SETTINGS"] = settings
    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)

    database = Database(settings.DATABASE_PATH)
    database.init_app(app)
    database.init_schema()
    if settings.SEED_DATABASE:
        seed(database)

    produtos = ProdutoModel(database)
    usuarios = UsuarioModel(database)
    pedidos = PedidoModel(database)
    tokens = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    auth = Auth(settings, tokens, usuarios)

    app.register_blueprint(create_produto_blueprint(ProdutoController(produtos), auth))
    app.register_blueprint(create_usuario_blueprint(UsuarioController(usuarios, tokens), auth))
    app.register_blueprint(create_pedido_blueprint(
        PedidoController(pedidos, produtos, usuarios, NotificationService()), auth))
    app.register_blueprint(create_relatorio_blueprint(RelatorioController(RelatorioModel(database)), auth))
    app.register_blueprint(create_sistema_blueprint(SistemaController(SistemaModel(database), settings), auth))
    register_error_handlers(app)
    return app
