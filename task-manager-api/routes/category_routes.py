from flask import Blueprint, jsonify, request


def create_category_blueprint(controller, auth):
    category_bp = Blueprint('categories', __name__)

    @category_bp.get('/categories')
    def get_categories():
        return jsonify(controller.list_categories()), 200

    @category_bp.post('/categories')
    @auth.require_admin
    def create_category():
        return jsonify(controller.create(request.get_json())), 201

    @category_bp.put('/categories/<int:category_id>')
    @auth.require_admin
    def update_category(category_id):
        return jsonify(controller.update(category_id, request.get_json())), 200

    @category_bp.delete('/categories/<int:category_id>')
    @auth.require_admin
    def delete_category(category_id):
        controller.delete(category_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    return category_bp
