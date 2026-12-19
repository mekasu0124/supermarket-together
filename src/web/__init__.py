from flask import Flask

from .. import store


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "supermarket-together"
    store.seed_from_json()

    from .routes import bp

    app.register_blueprint(bp)
    return app
