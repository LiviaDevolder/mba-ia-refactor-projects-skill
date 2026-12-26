from flask import Blueprint, g, jsonify

from src.routes.http import read_json


def create_user_blueprint(users, guard):
    bp = Blueprint('users', __name__)

    @bp.get('/users')
    @guard.admin
    def list_users():
        return jsonify(users.list())

    @bp.get('/users/<int:user_id>')
    @guard.user
    def get_user(user_id):
        return jsonify(users.get(user_id, g.actor))

    @bp.post('/users')
    def create_user():
        return jsonify(users.create(read_json(), guard.current_actor())), 201

    @bp.put('/users/<int:user_id>')
    @guard.user
    def update_user(user_id):
        return jsonify(users.update(user_id, read_json(), g.actor))

    @bp.delete('/users/<int:user_id>')
    @guard.user
    def delete_user(user_id):
        users.delete(user_id, g.actor)
        return jsonify({'message': 'Usuário deletado com sucesso'})

    @bp.get('/users/<int:user_id>/tasks')
    @guard.user
    def get_user_tasks(user_id):
        return jsonify(users.tasks(user_id, g.actor))

    return bp
