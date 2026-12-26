from flask import Blueprint, jsonify

from routes.request_body import read_json


def create_category_blueprint(controller, auth):
    blueprint = Blueprint('categories', __name__)

    @blueprint.get('/categories')
    def get_categories():
        return jsonify(controller.list_all(auth.optional_actor()))

    @blueprint.post('/categories')
    @auth.require_admin
    def create_category():
        return jsonify(controller.create(read_json()).to_dict()), 201

    @blueprint.put('/categories/<int:cat_id>')
    @auth.require_admin
    def update_category(cat_id):
        return jsonify(controller.update(cat_id, read_json()).to_dict())

    @blueprint.delete('/categories/<int:cat_id>')
    @auth.require_admin
    def delete_category(cat_id):
        controller.delete(cat_id)
        return jsonify({'message': 'Categoria deletada'})

    return blueprint
