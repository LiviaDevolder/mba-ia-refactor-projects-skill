from flask import Blueprint, jsonify

from middlewares.auth import require_admin
from routes import controller

report_bp = Blueprint("reports", __name__)


@report_bp.get("/reports/summary")
@require_admin
def summary_report():
    return jsonify(controller("reports").summary()), 200


@report_bp.get("/reports/user/<int:user_id>")
def user_report(user_id):
    return jsonify(controller("reports").user_report(user_id)), 200
