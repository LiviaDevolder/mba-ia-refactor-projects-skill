from flask import current_app


def controller(name):
    """Controller instanciado e injetado pela composition root (create_app)."""
    return current_app.extensions["task_manager"][name]
