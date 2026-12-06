from flask import Flask

import config


def create_app():
    app = Flask(__name__)

    if not config.SECRET_KEY:
        raise RuntimeError("SECRET_KEY is not set. Add it to .env (see .env.example).")
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    from app.routes import auth, dashboard, insights, meals, settings

    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(insights.bp)
    app.register_blueprint(meals.bp)
    app.register_blueprint(settings.bp)

    return app
