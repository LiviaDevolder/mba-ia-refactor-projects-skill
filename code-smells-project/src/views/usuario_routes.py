from flask import Blueprint, jsonify

from src.views.request_body import ler_json


def create_blueprint(controller, auth):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.require_admin
    def listar_usuarios():
        return jsonify({"dados": controller.listar(), "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    @auth.require_user
    def buscar_usuario(usuario_id, actor):
        return jsonify({"dados": controller.obter(usuario_id, actor), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller.criar(ler_json(), auth.actor())
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario, token = controller.login(ler_json())
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK", "token": token}), 200

    return bp
