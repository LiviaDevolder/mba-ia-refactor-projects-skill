from flask import Blueprint, jsonify, request

from middlewares.auth import ensure_admin, require_admin
from routes import controller

user_bp = Blueprint("users", __name__)

PRIVILEGED_USER_FIELDS = ("role", "active")


@user_bp.get("/users")
def get_users():
    return jsonify(controller("users").list_users()), 200


@user_bp.get("/users/<int:user_id>")
def get_user(user_id):
    return jsonify(controller("users").get_user(user_id)), 200


@user_bp.post("/users")
def create_user():
    return jsonify(controller("users").create(request.get_json())), 201


@user_bp.put("/users/<int:user_id>")
def update_user(user_id):
    payload = request.get_json()
    users = controller("users")
    users.get_or_404(user_id)
    if isinstance(payload, dict) and any(field in payload for field in PRIVILEGED_USER_FIELDS):
        ensure_admin()  # alterar papel/ativação exige credencial de administrador
    return jsonify(users.update(user_id, payload)), 200


@user_bp.delete("/users/<int:user_id>")
@require_admin
def delete_user(user_id):
    controller("users").delete(user_id)
    return jsonify({"message": "Usuário deletado com sucesso"}), 200


@user_bp.get("/users/<int:user_id>/tasks")
def get_user_tasks(user_id):
    return jsonify(controller("users").list_user_tasks(user_id)), 200


@user_bp.post("/login")
def login():
    return jsonify(controller("auth").login(request.get_json())), 200
