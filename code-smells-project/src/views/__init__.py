from src.views.admin_routes import admin_bp
from src.views.home_routes import home_bp
from src.views.pedido_routes import pedido_bp
from src.views.produto_routes import produto_bp
from src.views.relatorio_routes import relatorio_bp
from src.views.usuario_routes import usuario_bp

ALL_BLUEPRINTS = (home_bp, produto_bp, usuario_bp, pedido_bp, relatorio_bp, admin_bp)
