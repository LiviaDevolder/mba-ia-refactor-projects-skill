from flask import Blueprint, jsonify, request


def criar_blueprint(controller, auth):
    """controller: função que devolve o PedidoController da requisição atual."""
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @auth.exigir_usuario
    def criar_pedido(ator):
        pedido = controller().criar(request.get_json(silent=True), ator)
        return jsonify({"dados": pedido, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @auth.exigir_admin
    def listar_todos_pedidos():
        return jsonify({"dados": controller().listar_todos(), "sucesso": True})

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @auth.exigir_usuario
    def listar_pedidos_usuario(usuario_id, ator):
        return jsonify({"dados": controller().listar_do_usuario(usuario_id, ator), "sucesso": True})

    @bp.put("/pedidos/<int:pedido_id>/status")
    @auth.exigir_admin
    def atualizar_status_pedido(pedido_id):
        controller().atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"})

    return bp
