from flask import Blueprint, g, jsonify, request

from routes.request_body import read_json


def create_task_blueprint(controller, auth):
    blueprint = Blueprint('tasks', __name__)

    @blueprint.get('/tasks')
    @auth.require_user
    def get_tasks():
        return jsonify(controller.list_all(g.actor))

    @blueprint.get('/tasks/<int:task_id>')
    @auth.require_user
    def get_task(task_id):
        return jsonify(controller.get(task_id, g.actor))

    @blueprint.post('/tasks')
    @auth.require_user
    def create_task():
        return jsonify(controller.create(read_json(), g.actor).to_dict()), 201

    @blueprint.put('/tasks/<int:task_id>')
    @auth.require_user
    def update_task(task_id):
        return jsonify(controller.update(task_id, read_json(), g.actor).to_dict())

    @blueprint.delete('/tasks/<int:task_id>')
    @auth.require_user
    def delete_task(task_id):
        controller.delete(task_id, g.actor)
        return jsonify({'message': 'Task deletada com sucesso'})

    @blueprint.get('/tasks/search')
    @auth.require_user
    def search_tasks():
        return jsonify(controller.search(request.args, g.actor))

    @blueprint.get('/tasks/stats')
    @auth.require_user
    def task_stats():
        return jsonify(controller.stats(g.actor))

    return blueprint
