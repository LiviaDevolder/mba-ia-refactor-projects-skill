from flask import current_app


def container():
    """Controllers montados pela composition root (app.create_app)."""
    return current_app.extensions["container"]
