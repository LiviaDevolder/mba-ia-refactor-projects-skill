"""Montagem das dependências: controllers recebem models (com a conexão da requisição) e services."""
from flask import current_app

from src.controllers.admin_controller import AdminController
from src.controllers.health_controller import HealthController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.usuario_controller import UsuarioController
from src.models.admin_model import AdminModel
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.usuario_model import UsuarioModel


class Container:
    def __init__(self, settings, get_connection, notification_service):
        self.settings = settings
        self._get_connection = get_connection
        self.notification_service = notification_service

    def produto_controller(self):
        return ProdutoController(ProdutoModel(self._get_connection()))

    def usuario_controller(self):
        return UsuarioController(UsuarioModel(self._get_connection()))

    def pedido_controller(self):
        db = self._get_connection()
        return PedidoController(PedidoModel(db), ProdutoModel(db), self.notification_service)

    def relatorio_controller(self):
        return RelatorioController(PedidoModel(self._get_connection()))

    def admin_controller(self):
        return AdminController(AdminModel(self._get_connection()))

    def health_controller(self):
        db = self._get_connection()
        return HealthController(ProdutoModel(db), UsuarioModel(db), PedidoModel(db), self.settings.APP_ENV)


def container():
    """Container da aplicação atual (usado pela camada de rotas)."""
    return current_app.extensions["container"]
