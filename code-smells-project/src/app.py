"""Composition root: cria o app e liga config, banco, models, services, controllers e views."""
import logging
from functools import partial

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.database import fechar_db, get_db, inicializar_banco, transacao
from src.middlewares.auth import Autenticacao
from src.middlewares.error_handler import registrar_error_handlers
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.sistema_model import SistemaModel
from src.models.usuario_model import UsuarioModel
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes


def create_app(settings=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = settings or Settings()

    app = Flask(__name__)
    app.config["SETTINGS"] = settings
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)

    inicializar_banco(settings)
    app.teardown_appcontext(fechar_db)
    registrar_error_handlers(app)
    _registrar_rotas(app, settings)
    return app


def _registrar_rotas(app, settings):
    tokens = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    notificacoes = NotificationService()
    auth = Autenticacao(settings.ADMIN_TOKEN, tokens, lambda: UsuarioModel(get_db()))

    # A conexão é por requisição, então os controllers são montados a cada chamada.
    def produto_controller():
        return ProdutoController(ProdutoModel(get_db()))

    def usuario_controller():
        conexao = get_db()
        return UsuarioController(UsuarioModel(conexao), tokens, partial(transacao, conexao))

    def pedido_controller():
        conexao = get_db()
        return PedidoController(
            PedidoModel(conexao),
            ProdutoModel(conexao),
            UsuarioModel(conexao),
            notificacoes,
            partial(transacao, conexao),
        )

    def relatorio_controller():
        return RelatorioController(PedidoModel(get_db()))

    def sistema_controller():
        conexao = get_db()
        return SistemaController(SistemaModel(conexao), settings.ENVIRONMENT, partial(transacao, conexao))

    app.register_blueprint(produto_routes.criar_blueprint(produto_controller, auth))
    app.register_blueprint(usuario_routes.criar_blueprint(usuario_controller, auth))
    app.register_blueprint(pedido_routes.criar_blueprint(pedido_controller, auth))
    app.register_blueprint(relatorio_routes.criar_blueprint(relatorio_controller, auth))
    app.register_blueprint(sistema_routes.criar_blueprint(sistema_controller, auth))
