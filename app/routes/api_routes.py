"""REST JSON API для программного доступа и интеграционных тестов."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from app.auth.decorators import login_required
from app.db import DatabaseError, get_db
from app.repositories.meal_plan_repo import MealPlanRepository
from app.repositories.recipe_repo import RecipeRepository
from app.services.planner_service import PlannerError, PlannerService, parse_week_start
from app.services.recipe_service import AccessDeniedError, RecipeService, RecipeValidationError

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.get("/health")
def health():
    return jsonify(status="ok", service="MealCraft")


@api_bp.get("/recipes")
@login_required
def api_list_recipes():
    repo = RecipeRepository(get_db())
    recipes = repo.list_recipes(
        user_id=g.user["id"], is_admin=(g.user["role"] == "admin"),
        search_query=request.args.get("q", ""), sort_by=request.args.get("sort", "newest"),
    )
    return jsonify(count=len(recipes), items=recipes)


@api_bp.post("/recipes")
@login_required
def api_create_recipe():
    payload = request.get_json(silent=True) or {}
    svc = RecipeService(RecipeRepository(get_db()))
    try:
        recipe_id = svc.create_recipe(g.user, payload, payload.get("ingredients", []))
        return jsonify(svc.repo.get_by_id(recipe_id)), 201
    except (RecipeValidationError, DatabaseError) as exc:
        return jsonify(error=str(exc)), 400


@api_bp.get("/recipes/<int:recipe_id>")
@login_required
def api_get_recipe(recipe_id: int):
    svc = RecipeService(RecipeRepository(get_db()))
    try:
        recipe = svc.get_recipe_for_user(recipe_id, g.user)
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403
    if recipe is None:
        return jsonify(error="Рецепт не найден."), 404
    return jsonify(recipe)


@api_bp.delete("/recipes/<int:recipe_id>")
@login_required
def api_delete_recipe(recipe_id: int):
    svc = RecipeService(RecipeRepository(get_db()))
    try:
        svc.delete_recipe(recipe_id, g.user)
        return jsonify(deleted=True, id=recipe_id)
    except LookupError as exc:
        return jsonify(error=str(exc)), 404
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403


@api_bp.get("/shopping-list")
@login_required
def api_shopping_list():
    db = get_db()
    svc = PlannerService(MealPlanRepository(db), RecipeRepository(db))
    week_start = parse_week_start(request.args.get("week"))
    return jsonify(svc.build_shopping_list(g.user, week_start))


@api_bp.post("/planner")
@login_required
def api_add_plan():
    payload = request.get_json(silent=True) or {}
    db = get_db()
    svc = PlannerService(MealPlanRepository(db), RecipeRepository(db))
    try:
        item_id = svc.add_meal_to_plan(
            user=g.user,
            recipe_id=int(payload.get("recipe_id", 0)),
            week_start=parse_week_start(payload.get("week_start")),
            day_of_week=int(payload.get("day_of_week", 1)),
            meal_type=str(payload.get("meal_type", "lunch")),
            servings=float(payload.get("servings", 1)),
            notes=str(payload.get("notes", "")),
        )
        return jsonify(id=item_id, status="created"), 201
    except AccessDeniedError as exc:
        return jsonify(error=str(exc)), 403
    except (PlannerError, ValueError, DatabaseError) as exc:
        return jsonify(error=str(exc)), 400
