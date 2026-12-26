from flask import Blueprint, g, jsonify


def create_report_blueprint(controller, auth):
    blueprint = Blueprint('reports', __name__)

    @blueprint.get('/reports/summary')
    @auth.require_admin
    def summary_report():
        return jsonify(controller.summary())

    @blueprint.get('/reports/user/<int:user_id>')
    @auth.require_user
    def user_report(user_id):
        return jsonify(controller.user_report(user_id, g.actor))

    return blueprint
