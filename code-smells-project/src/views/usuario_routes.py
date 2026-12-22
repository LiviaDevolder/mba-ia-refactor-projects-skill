"""Rotas HTTP de usuários e login."""
from flask import Blueprint, jsonify, request


def create_usuario_blueprint(controller, auth):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.require_admin
    def listar_usuarios():
        return jsonify({"dados": controller.listar(), "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    @auth.require_user
    def buscar_usuario(usuario_id, actor):
        return jsonify({"dados": controller.buscar_por_id(usuario_id, actor), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller.criar(request.get_json(silent=True))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario = controller.login(request.get_json(silent=True))
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200

    return bp
