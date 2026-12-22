from datetime import datetime

from flask import Blueprint

home_bp = Blueprint('home', __name__)


@home_bp.get('/health')
def health():
    return {'status': 'ok', 'timestamp': str(datetime.now())}


@home_bp.get('/')
def index():
    return {'message': 'Task Manager API', 'version': '1.0'}
