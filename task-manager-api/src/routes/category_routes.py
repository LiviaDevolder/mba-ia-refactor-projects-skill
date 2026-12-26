from flask import Blueprint, jsonify

from src.routes.http import read_json


def create_category_blueprint(categories, guard):
    bp = Blueprint('categories', __name__)

    @bp.get('/categories')
    def list_categories():
        return jsonify(categories.list(guard.current_actor()))

    @bp.post('/categories')
    @guard.admin
    def create_category():
        return jsonify(categories.create(read_json())), 201

    @bp.put('/categories/<int:category_id>')
    @guard.admin
    def update_category(category_id):
        return jsonify(categories.update(category_id, read_json()))

    @bp.delete('/categories/<int:category_id>')
    @guard.admin
    def delete_category(category_id):
        categories.delete(category_id)
        return jsonify({'message': 'Categoria deletada'})

    return bp
