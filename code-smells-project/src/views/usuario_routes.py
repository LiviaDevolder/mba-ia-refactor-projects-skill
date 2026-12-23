from flask import Blueprint, jsonify, request


def criar_blueprint(controller, auth):
    """controller: função que devolve o UsuarioController da requisição atual."""
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.exigir_admin
    def listar_usuarios():
        return jsonify({"dados": controller().listar(), "sucesso": True})

    @bp.get("/usuarios/<int:usuario_id>")
    @auth.exigir_usuario
    def buscar_usuario(usuario_id, ator):
        return jsonify({"dados": controller().obter(usuario_id, ator), "sucesso": True})

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller().criar(request.get_json(silent=True))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario, token = controller().login(request.get_json(silent=True))
        return jsonify({"dados": usuario, "token": token, "sucesso": True, "mensagem": "Login OK"})

    return bp
