from flask import Blueprint, jsonify

from middlewares.auth import require_admin


def create_report_blueprint(controller):
    report_bp = Blueprint('reports', __name__)

    @report_bp.get('/reports/summary')
    @require_admin
    def summary_report():
        return jsonify(controller.summary()), 200

    @report_bp.get('/reports/user/<int:user_id>')
    @require_admin
    def user_report(user_id):
        return jsonify(controller.user_report(user_id)), 200

    return report_bp
