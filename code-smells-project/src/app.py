"""Composition root: cria o app e injeta as dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.database import Database
from src.middlewares.auth import Auth
from src.middlewares.error_handler import register_error_handlers
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.relatorio_model import RelatorioModel
from src.models.sistema_model import SistemaModel
from src.models.usuario_model import UsuarioModel
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.utils.constants import CORPO_MAX_BYTES
from src.utils.json_provider import StrictJSONProvider
from src.views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.json = StrictJSONProvider(app)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    app.config["MAX_CONTENT_LENGTH"] = CORPO_MAX_BYTES
    app.config["SETTINGS"] = settings
    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)

    database = Database(settings.DATABASE_PATH)
    database.initialize(seed_usuarios=settings.SEED_DATABASE)
    app.teardown_appcontext(database.close)

    produtos, usuarios, pedidos = ProdutoModel(database), UsuarioModel(database), PedidoModel(database)
    tokens = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    auth = Auth(tokens, usuarios, settings.ADMIN_TOKEN)

    blueprints = (
        produto_routes.create_blueprint(ProdutoController(produtos), auth),
        usuario_routes.create_blueprint(UsuarioController(usuarios, tokens), auth),
        pedido_routes.create_blueprint(PedidoController(pedidos, usuarios, NotificationService()), auth),
        relatorio_routes.create_blueprint(RelatorioController(RelatorioModel(database)), auth),
        sistema_routes.create_blueprint(
            SistemaController(SistemaModel(database), produtos, usuarios, pedidos), auth
        ),
    )
    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    register_error_handlers(app)
    return app
