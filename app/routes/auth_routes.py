"""Маршруты аутентификации, регистрации и личного профиля."""
from __future__ import annotations

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from app.auth.decorators import login_required
from app.db import DatabaseError, get_db
from app.repositories.user_repo import UserRepository
from app.services.auth_service import AuthError, AuthService

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("recipes.list_recipes"))

    form_values = {"username": "", "email": ""}
    if request.method == "POST":
        username = request.form.get("username", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")
        form_values = {"username": username, "email": email}

        svc = AuthService(UserRepository(get_db()))
        try:
            user = svc.register_user(username, email, password, password_confirm)
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Регистрация успешна! Добро пожаловать, {user['username']}.", "success")
            return redirect(url_for("recipes.list_recipes"))
        except (AuthError, DatabaseError) as exc:
            flash(str(exc), "danger")

    return render_template("auth/register.html", form_values=form_values)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("recipes.list_recipes"))

    identifier = ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "")
        password = request.form.get("password", "")
        svc = AuthService(UserRepository(get_db()))
        try:
            user = svc.authenticate(identifier, password)
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Вы вошли как {user['username']}.", "success")
            next_url = request.args.get("next") or request.form.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("recipes.list_recipes"))
        except AuthError as exc:
            flash(str(exc), "danger")

    return render_template("auth/login.html", identifier=identifier)


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    svc = AuthService(UserRepository(get_db()))
    if request.method == "POST":
        action = request.form.get("action", "profile")
        try:
            if action == "password":
                svc.change_password(
                    g.user["id"],
                    request.form.get("current_password", ""),
                    request.form.get("new_password", ""),
                    request.form.get("confirm_password", ""),
                )
                flash("Пароль успешно изменён.", "success")
            else:
                goal = int(request.form.get("daily_calorie_goal", g.user["daily_calorie_goal"]))
                svc.update_profile(g.user["id"], request.form.get("username", ""), goal)
                flash("Настройки профиля сохранены.", "success")
            return redirect(url_for("auth.profile"))
        except (AuthError, DatabaseError, ValueError) as exc:
            flash(str(exc), "danger")

    return render_template("auth/profile.html")
