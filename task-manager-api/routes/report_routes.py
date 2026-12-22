from flask import Blueprint, jsonify

from middlewares.auth import require_admin, require_user
from routes._container import container

report_bp = Blueprint('reports', __name__)


@report_bp.get('/reports/summary')
@require_admin
def summary_report():
    return jsonify(container().reports.summary()), 200


@report_bp.get('/reports/user/<int:user_id>')
@require_user
def user_report(user_id, actor):
    return jsonify(container().reports.user_report(user_id, actor)), 200
