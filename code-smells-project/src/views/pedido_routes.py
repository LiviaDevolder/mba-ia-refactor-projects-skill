"""Rotas HTTP de pedidos."""
from flask import Blueprint, current_app, jsonify, request

from src.controllers.pedido_controller import PedidoController
from src.database import get_db

pedido_bp = Blueprint("pedidos", __name__)


def _controller():
    return PedidoController(get_db(), current_app.extensions["notification_service"])


@pedido_bp.post("/pedidos")
def criar_pedido():
    resultado = _controller().criar(request.get_json(silent=True))
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


@pedido_bp.get("/pedidos")
def listar_todos_pedidos():
    return jsonify({"dados": _controller().listar(), "sucesso": True}), 200


@pedido_bp.get("/pedidos/usuario/<int:usuario_id>")
def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": _controller().listar(usuario_id), "sucesso": True}), 200


@pedido_bp.put("/pedidos/<int:pedido_id>/status")
def atualizar_status_pedido(pedido_id):
    _controller().atualizar_status(pedido_id, request.get_json(silent=True))
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
