"""Фабрика Flask-приложения MealCraft."""
from __future__ import annotations

from app.config import Config
from migrations.migrator import apply_migrations


def create_app(config_object=Config):
    from flask import Flask, g, render_template, session
    from app.auth.security import get_csrf_token, verify_csrf_token
    from app.db import get_db, init_db_hooks
    from app.repositories.user_repo import UserRepository
    from app.routes.admin_routes import admin_bp
    from app.routes.api_routes import api_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.planner_routes import planner_bp
    from app.routes.recipe_routes import recipes_bp

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object)

    if app.config.get("DATABASE_PATH") != ":memory:":
        apply_migrations(app.config["DATABASE_PATH"])

    init_db_hooks(app)

    @app.before_request
    def load_current_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            repo = UserRepository(get_db())
            user = repo.get_by_id(int(user_id))
            if user is None or not user["is_active"]:
                session.clear()
                g.user = None
            else:
                g.user = user
        verify_csrf_token()

    @app.context_processor
    def inject_globals():
        return {"current_user": getattr(g, "user", None), "csrf_token": get_csrf_token}

    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(planner_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html", message=getattr(error, "description", "Доступ запрещён.")), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html", message=getattr(error, "description", "Страница не найдена.")), 404

    return app
