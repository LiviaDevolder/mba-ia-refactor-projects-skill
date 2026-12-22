"""Rotas HTTP de pedidos (dono do pedido ou admin)."""
from flask import Blueprint, jsonify, request


def create_pedido_blueprint(controller, auth):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @auth.require_user
    def criar_pedido(actor):
        resultado = controller.criar(request.get_json(silent=True), actor)
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @auth.require_admin
    def listar_todos_pedidos():
        return jsonify({"dados": controller.listar_todos(), "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @auth.require_user
    def listar_pedidos_usuario(usuario_id, actor):
        return jsonify({"dados": controller.listar_do_usuario(usuario_id, actor), "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @auth.require_admin
    def atualizar_status_pedido(pedido_id):
        controller.atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
