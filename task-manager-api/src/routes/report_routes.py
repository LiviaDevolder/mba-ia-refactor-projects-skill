from flask import Blueprint, g, jsonify


def create_report_blueprint(reports, guard):
    bp = Blueprint('reports', __name__)

    @bp.get('/reports/summary')
    @guard.admin
    def summary_report():
        return jsonify(reports.summary())

    @bp.get('/reports/user/<int:user_id>')
    @guard.user
    def user_report(user_id):
        return jsonify(reports.user(user_id, g.actor))

    return bp
