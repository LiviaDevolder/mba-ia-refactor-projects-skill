from flask import Blueprint, g, jsonify

from routes.request_body import read_json


def create_user_blueprint(controller, auth_controller, auth):
    blueprint = Blueprint('users', __name__)

    @blueprint.get('/users')
    @auth.require_admin
    def get_users():
        return jsonify(controller.list_all())

    @blueprint.get('/users/<int:user_id>')
    @auth.require_user
    def get_user(user_id):
        return jsonify(controller.get_with_tasks(user_id, g.actor))

    @blueprint.post('/users')
    def create_user():
        actor = auth.optional_actor()
        return jsonify(controller.create(read_json(), actor).to_dict()), 201

    @blueprint.put('/users/<int:user_id>')
    @auth.require_user
    def update_user(user_id):
        return jsonify(controller.update(user_id, read_json(), g.actor).to_dict())

    @blueprint.delete('/users/<int:user_id>')
    @auth.require_admin
    def delete_user(user_id):
        controller.delete(user_id)
        return jsonify({'message': 'Usuário deletado com sucesso'})

    @blueprint.get('/users/<int:user_id>/tasks')
    @auth.require_user
    def get_user_tasks(user_id):
        return jsonify(controller.list_tasks(user_id, g.actor))

    @blueprint.post('/login')
    def login():
        user, token = auth_controller.login(read_json())
        return jsonify({'message': 'Login realizado com sucesso', 'user': user.to_dict(), 'token': token})

    return blueprint
