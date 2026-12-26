from flask import Blueprint, jsonify

from src.routes.http import read_json


def create_auth_blueprint(auth):
    bp = Blueprint('auth', __name__)

    @bp.post('/login')
    def login():
        return jsonify(auth.login(read_json()))

    return bp
