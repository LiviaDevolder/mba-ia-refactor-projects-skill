from flask import Blueprint, jsonify


def create_report_blueprint(controller, auth):
    report_bp = Blueprint('reports', __name__)

    @report_bp.get('/reports/summary')
    @auth.require_admin
    def summary_report():
        return jsonify(controller.summary()), 200

    @report_bp.get('/reports/user/<int:user_id>')
    @auth.require_user
    def user_report(user_id, actor):
        return jsonify(controller.user_report(user_id, actor)), 200

    return report_bp
