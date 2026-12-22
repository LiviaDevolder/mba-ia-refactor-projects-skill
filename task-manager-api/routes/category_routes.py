from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin
from routes._container import container

category_bp = Blueprint('categories', __name__)


@category_bp.get('/categories')
def get_categories():
    return jsonify(container().categories.list()), 200


@category_bp.post('/categories')
@require_admin
def create_category():
    return jsonify(container().categories.create(request.get_json())), 201


@category_bp.put('/categories/<int:cat_id>')
@require_admin
def update_category(cat_id):
    return jsonify(container().categories.update(cat_id, request.get_json())), 200


@category_bp.delete('/categories/<int:cat_id>')
@require_admin
def delete_category(cat_id):
    container().categories.delete(cat_id)
    return jsonify({'message': 'Categoria deletada'}), 200
