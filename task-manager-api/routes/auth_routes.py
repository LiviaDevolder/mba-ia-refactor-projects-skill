from flask import Blueprint, jsonify, request


def create_auth_blueprint(controller):
    auth_bp = Blueprint('auth', __name__)

    @auth_bp.post('/login')
    def login():
        session_data = controller.login(request.get_json())
        return jsonify({'message': 'Login realizado com sucesso', **session_data}), 200

    return auth_bp
