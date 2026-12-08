"""WSGI entry point for the RAM price prediction web application."""

from webapp import create_app

application = create_app()
app = application


if __name__ == "__main__":
    app.run()
