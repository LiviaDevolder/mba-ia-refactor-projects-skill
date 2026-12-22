from flask import Blueprint, jsonify, request

from middlewares.auth import require_user
from routes._container import container

task_bp = Blueprint('tasks', __name__)


@task_bp.get('/tasks')
def get_tasks():
    return jsonify(container().tasks.list()), 200


@task_bp.get('/tasks/<int:task_id>')
def get_task(task_id):
    return jsonify(container().tasks.get(task_id)), 200


@task_bp.post('/tasks')
@require_user
def create_task(actor):
    return jsonify(container().tasks.create(request.get_json(), actor)), 201


@task_bp.put('/tasks/<int:task_id>')
@require_user
def update_task(task_id, actor):
    return jsonify(container().tasks.update(task_id, request.get_json(), actor)), 200


@task_bp.delete('/tasks/<int:task_id>')
@require_user
def delete_task(task_id, actor):
    container().tasks.delete(task_id, actor)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


@task_bp.get('/tasks/search')
def search_tasks():
    args = request.args
    result = container().tasks.search(args.get('q', ''), args.get('status', ''),
                                      args.get('priority', ''), args.get('user_id', ''))
    return jsonify(result), 200


@task_bp.get('/tasks/stats')
def task_stats():
    return jsonify(container().tasks.stats()), 200
