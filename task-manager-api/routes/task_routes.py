from flask import Blueprint, jsonify, request

from routes import controller
from utils.validators import parse_search_filters

task_bp = Blueprint("tasks", __name__)


@task_bp.get("/tasks")
def get_tasks():
    return jsonify(controller("tasks").list_tasks()), 200


@task_bp.get("/tasks/<int:task_id>")
def get_task(task_id):
    return jsonify(controller("tasks").get_task(task_id)), 200


@task_bp.post("/tasks")
def create_task():
    return jsonify(controller("tasks").create(request.get_json())), 201


@task_bp.put("/tasks/<int:task_id>")
def update_task(task_id):
    return jsonify(controller("tasks").update(task_id, request.get_json())), 200


@task_bp.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    controller("tasks").delete(task_id)
    return jsonify({"message": "Task deletada com sucesso"}), 200


@task_bp.get("/tasks/search")
def search_tasks():
    return jsonify(controller("tasks").search(**parse_search_filters(request.args))), 200


@task_bp.get("/tasks/stats")
def task_stats():
    return jsonify(controller("tasks").stats()), 200
