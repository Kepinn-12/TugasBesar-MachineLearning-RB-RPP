"""Flask application package."""

from flask import Flask


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    from webapp.routes import web

    app.register_blueprint(web)
    return app
