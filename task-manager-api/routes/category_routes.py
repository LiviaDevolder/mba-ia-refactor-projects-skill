from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin
from routes import controller

category_bp = Blueprint("categories", __name__)


@category_bp.get("/categories")
def get_categories():
    return jsonify(controller("categories").list_categories()), 200


@category_bp.post("/categories")
def create_category():
    return jsonify(controller("categories").create(request.get_json())), 201


@category_bp.put("/categories/<int:cat_id>")
def update_category(cat_id):
    return jsonify(controller("categories").update(cat_id, request.get_json())), 200


@category_bp.delete("/categories/<int:cat_id>")
@require_admin
def delete_category(cat_id):
    controller("categories").delete(cat_id)
    return jsonify({"message": "Categoria deletada"}), 200
