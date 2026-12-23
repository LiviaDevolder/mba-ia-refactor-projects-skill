from flask import Blueprint, jsonify, request


def create_user_blueprint(controller, auth):
    user_bp = Blueprint('users', __name__)

    @user_bp.get('/users')
    @auth.require_admin
    def get_users():
        return jsonify(controller.list_users()), 200

    @user_bp.get('/users/<int:user_id>')
    @auth.require_user
    def get_user(user_id, actor):
        return jsonify(controller.get_user(user_id, actor)), 200

    @user_bp.get('/users/<int:user_id>/tasks')
    @auth.require_user
    def get_user_tasks(user_id, actor):
        return jsonify(controller.list_user_tasks(user_id, actor)), 200

    @user_bp.post('/users')
    @auth.optional_user
    def create_user(actor):
        return jsonify(controller.create(request.get_json(), actor)), 201

    @user_bp.put('/users/<int:user_id>')
    @auth.require_user
    def update_user(user_id, actor):
        return jsonify(controller.update(user_id, request.get_json(), actor)), 200

    @user_bp.delete('/users/<int:user_id>')
    @auth.require_user
    def delete_user(user_id, actor):
        controller.delete(user_id, actor)
        return jsonify({'message': 'Usuário deletado com sucesso'}), 200

    return user_bp
