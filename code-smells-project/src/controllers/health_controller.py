"""Health check: status e contagens, sem dados sensíveis de configuração."""
from src.utils.constants import API_VERSION


class HealthController:
    def __init__(self, produto_model, usuario_model, pedido_model, app_env):
        self.produtos = produto_model
        self.usuarios = usuario_model
        self.pedidos = pedido_model
        self.app_env = app_env

    def status(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": {
                "produtos": self.produtos.count(),
                "usuarios": self.usuarios.count(),
                "pedidos": self.pedidos.count(),
            },
            "versao": API_VERSION,
            "ambiente": self.app_env,
        }
