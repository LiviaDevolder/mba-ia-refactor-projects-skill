from flask import Blueprint, g, jsonify, request

from src.routes.http import read_json


def create_task_blueprint(tasks, guard):
    bp = Blueprint('tasks', __name__)

    @bp.get('/tasks')
    @guard.user
    def list_tasks():
        return jsonify(tasks.list(g.actor))

    @bp.get('/tasks/<int:task_id>')
    @guard.user
    def get_task(task_id):
        return jsonify(tasks.get(task_id, g.actor))

    @bp.post('/tasks')
    @guard.user
    def create_task():
        return jsonify(tasks.create(read_json(), g.actor)), 201

    @bp.put('/tasks/<int:task_id>')
    @guard.user
    def update_task(task_id):
        return jsonify(tasks.update(task_id, read_json(), g.actor))

    @bp.delete('/tasks/<int:task_id>')
    @guard.user
    def delete_task(task_id):
        tasks.delete(task_id, g.actor)
        return jsonify({'message': 'Task deletada com sucesso'})

    @bp.get('/tasks/search')
    @guard.user
    def search_tasks():
        return jsonify(tasks.search(request.args, g.actor))

    @bp.get('/tasks/stats')
    @guard.user
    def task_stats():
        return jsonify(tasks.stats(g.actor))

    return bp
