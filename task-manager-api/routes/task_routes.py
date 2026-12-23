from flask import Blueprint, jsonify, request


def create_task_blueprint(controller, auth):
    task_bp = Blueprint('tasks', __name__)

    @task_bp.get('/tasks')
    @auth.require_user
    def get_tasks(actor):
        return jsonify(controller.list_tasks(actor)), 200

    @task_bp.get('/tasks/<int:task_id>')
    @auth.require_user
    def get_task(task_id, actor):
        return jsonify(controller.get_task(task_id, actor)), 200

    @task_bp.get('/tasks/search')
    @auth.require_user
    def search_tasks(actor):
        return jsonify(controller.search(
            actor,
            text=request.args.get('q', ''),
            status=request.args.get('status', ''),
            priority=request.args.get('priority', ''),
            user_id=request.args.get('user_id', ''),
        )), 200

    @task_bp.get('/tasks/stats')
    def task_stats():
        return jsonify(controller.stats()), 200

    @task_bp.post('/tasks')
    @auth.require_user
    def create_task(actor):
        return jsonify(controller.create(request.get_json(), actor)), 201

    @task_bp.put('/tasks/<int:task_id>')
    @auth.require_user
    def update_task(task_id, actor):
        return jsonify(controller.update(task_id, request.get_json(), actor)), 200

    @task_bp.delete('/tasks/<int:task_id>')
    @auth.require_user
    def delete_task(task_id, actor):
        controller.delete(task_id, actor)
        return jsonify({'message': 'Task deletada com sucesso'}), 200

    return task_bp
