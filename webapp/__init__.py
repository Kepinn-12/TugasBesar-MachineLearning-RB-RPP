"""Flask application package."""

import os
import secrets

from flask import Flask


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

    from webapp.routes import web

    app.register_blueprint(web)
    return app
