from flask import Blueprint, jsonify, request

from middlewares.auth import optional_user, require_admin, require_user
from routes._container import container

user_bp = Blueprint('users', __name__)


@user_bp.get('/users')
@require_admin
def get_users():
    return jsonify(container().users.list()), 200


@user_bp.get('/users/<int:user_id>')
@require_user
def get_user(user_id, actor):
    return jsonify(container().users.get(user_id, actor)), 200


@user_bp.post('/users')
@optional_user
def create_user(actor):
    return jsonify(container().users.create(request.get_json(), actor)), 201


@user_bp.put('/users/<int:user_id>')
@require_user
def update_user(user_id, actor):
    return jsonify(container().users.update(user_id, request.get_json(), actor)), 200


@user_bp.delete('/users/<int:user_id>')
@require_admin
def delete_user(user_id):
    container().users.delete(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


@user_bp.get('/users/<int:user_id>/tasks')
@require_user
def get_user_tasks(user_id, actor):
    return jsonify(container().users.tasks(user_id, actor)), 200


@user_bp.post('/login')
def login():
    return jsonify(container().users.login(request.get_json())), 200
