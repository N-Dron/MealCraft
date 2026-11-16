"""Маршруты недельного меню и автоматического списка покупок."""
from __future__ import annotations

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, url_for
from app.auth.decorators import login_required
from app.db import DatabaseError, get_db
from app.models.entities import DAYS_RU, MEAL_TYPES_RU
from app.repositories.meal_plan_repo import MealPlanRepository
from app.repositories.recipe_repo import RecipeRepository
from app.services.planner_service import PlannerError, PlannerService, parse_week_start
from app.services.recipe_service import AccessDeniedError

planner_bp = Blueprint("planner", __name__)


@planner_bp.get("/planner")
@login_required
def week_plan():
    db = get_db()
    plan_repo = MealPlanRepository(db)
    recipe_repo = RecipeRepository(db)
    svc = PlannerService(plan_repo, recipe_repo)

    week_start = parse_week_start(request.args.get("week"))
    schedule = svc.get_week_schedule(g.user, week_start)
    available_recipes = recipe_repo.list_recipes(
        user_id=g.user["id"], is_admin=(g.user["role"] == "admin"), sort_by="title_asc",
    )
    return render_template(
        "planner/week.html", schedule=schedule, available_recipes=available_recipes,
        days_ru=DAYS_RU, meal_types_ru=MEAL_TYPES_RU,
    )


@planner_bp.post("/planner/add")
@login_required
def add_to_plan():
    db = get_db()
    svc = PlannerService(MealPlanRepository(db), RecipeRepository(db))
    week_start = parse_week_start(request.form.get("week_start"))
    try:
        recipe_id = int(request.form.get("recipe_id", 0))
        day_of_week = int(request.form.get("day_of_week", 1))
        meal_type = request.form.get("meal_type", "lunch")
        servings = float(str(request.form.get("servings", "1")).replace(",", "."))
        notes = request.form.get("notes", "")
        svc.add_meal_to_plan(g.user, recipe_id, week_start, day_of_week, meal_type, servings, notes)
        flash("Блюдо добавлено в недельное меню.", "success")
    except AccessDeniedError as exc:
        abort(403, description=str(exc))
    except (PlannerError, DatabaseError, ValueError) as exc:
        flash(str(exc), "danger")

    return redirect(url_for("planner.week_plan", week=week_start))


@planner_bp.post("/planner/<int:item_id>/delete")
@login_required
def delete_from_plan(item_id: int):
    db = get_db()
    svc = PlannerService(MealPlanRepository(db), RecipeRepository(db))
    try:
        week_start = svc.remove_meal_item(item_id, g.user)
        flash("Запись удалена из меню.", "info")
        return redirect(url_for("planner.week_plan", week=week_start))
    except LookupError as exc:
        abort(404, description=str(exc))
    except AccessDeniedError as exc:
        abort(403, description=str(exc))


@planner_bp.post("/planner/clear")
@login_required
def clear_week():
    db = get_db()
    plan_repo = MealPlanRepository(db)
    week_start = parse_week_start(request.form.get("week_start"))
    removed = plan_repo.clear_week(g.user["id"], week_start)
    flash(f"Недельный план очищен (удалено позиций: {removed}).", "info")
    return redirect(url_for("planner.week_plan", week=week_start))


@planner_bp.get("/shopping-list")
@login_required
def shopping_list():
    db = get_db()
    svc = PlannerService(MealPlanRepository(db), RecipeRepository(db))
    week_start = parse_week_start(request.args.get("week"))
    shopping = svc.build_shopping_list(g.user, week_start)
    return render_template("planner/shopping_list.html", shopping=shopping)


@planner_bp.post("/shopping-list/toggle")
@login_required
def toggle_shopping_item():
    db = get_db()
    plan_repo = MealPlanRepository(db)
    week_start = parse_week_start(request.form.get("week_start"))
    try:
        ingredient_id = int(request.form.get("ingredient_id", 0))
        unit = request.form.get("unit", "г")
        is_checked = plan_repo.toggle_checked(g.user["id"], week_start, ingredient_id, unit)
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify(ok=True, is_checked=is_checked)
    except (ValueError, DatabaseError) as exc:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify(ok=False, error=str(exc)), 400
        flash(str(exc), "danger")
    return redirect(url_for("planner.shopping_list", week=week_start))
