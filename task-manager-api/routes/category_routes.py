from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin


def create_category_blueprint(controller):
    category_bp = Blueprint('categories', __name__)

    @category_bp.get('/categories')
    def get_categories():
        return jsonify(controller.list_with_task_count()), 200

    @category_bp.post('/categories')
    def create_category():
        category = controller.create(request.get_json())
        return jsonify(category.to_dict()), 201

    @category_bp.put('/categories/<int:category_id>')
    def update_category(category_id):
        category = controller.update(category_id, request.get_json())
        return jsonify(category.to_dict()), 200

    @category_bp.delete('/categories/<int:category_id>')
    @require_admin
    def delete_category(category_id):
        controller.delete(category_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    return category_bp
