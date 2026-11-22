"""Административная панель управления пользователями, категориями и рецептами."""
from __future__ import annotations

import re
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from app.auth.decorators import admin_required
from app.db import DatabaseError, get_db
from app.repositories.recipe_repo import RecipeRepository
from app.repositories.user_repo import UserRepository

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _make_slug(text: str) -> str:
    translit = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "",
        "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    raw = "".join(translit.get(ch, ch) for ch in text.strip().lower())
    return re.sub(r"[^a-z0-9]+", "-", raw).strip("-") or "category"


@admin_bp.get("/")
@admin_required
def dashboard():
    db = get_db()
    user_repo = UserRepository(db)
    recipe_repo = RecipeRepository(db)

    users = user_repo.list_all()
    categories = recipe_repo.list_categories()
    all_recipes = recipe_repo.list_recipes(user_id=g.user["id"], is_admin=True, scope="accessible")
    return render_template("admin/dashboard.html", users=users, categories=categories, all_recipes=all_recipes)


@admin_bp.post("/users/<int:user_id>/update")
@admin_required
def update_user(user_id: int):
    if user_id == g.user["id"]:
        flash("Нельзя изменить собственный статус блокировки или снять права администратора.", "warning")
        return redirect(url_for("admin.dashboard"))

    role = request.form.get("role", "user")
    if role not in ("user", "admin"):
        flash("Недопустимая роль пользователя.", "danger")
        return redirect(url_for("admin.dashboard"))

    is_active = request.form.get("is_active") == "1"
    repo = UserRepository(get_db())
    try:
        repo.set_active_and_role(user_id, is_active=is_active, role=role)
        flash("Права и статус пользователя обновлены.", "success")
    except DatabaseError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.dashboard"))


@admin_bp.post("/categories/create")
@admin_required
def create_category():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if len(name) < 2 or len(name) > 60:
        flash("Название категории должно быть от 2 до 60 символов.", "danger")
        return redirect(url_for("admin.dashboard"))

    repo = RecipeRepository(get_db())
    try:
        repo.create_category(name=name, slug=_make_slug(name), description=description, created_by=g.user["id"])
        flash(f"Категория «{name}» добавлена.", "success")
    except DatabaseError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.dashboard"))
