"""Rotas HTTP de index e health check."""
from flask import Blueprint, current_app, jsonify

from src.controllers.system_controller import SystemController
from src.database import get_db

system_bp = Blueprint("system", __name__)


def _controller():
    return SystemController(get_db(), current_app.config["SETTINGS"].ENVIRONMENT)


@system_bp.get("/")
def index():
    return jsonify(_controller().index())


@system_bp.get("/health")
def health_check():
    saudavel, corpo = _controller().health()
    return jsonify(corpo), 200 if saudavel else 500
