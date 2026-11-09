"""Маршруты каталога рецептов, CRUD операций и поиска блюд по ингредиентам."""
from __future__ import annotations

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from app.auth.decorators import login_required
from app.db import DatabaseError, get_db
from app.models.entities import ALLOWED_UNITS, DAYS_RU, INGREDIENT_GROUPS, MEAL_TYPES_RU
from app.repositories.recipe_repo import RecipeRepository
from app.services.planner_service import get_week_start
from app.services.recipe_service import AccessDeniedError, RecipeService, RecipeValidationError

recipes_bp = Blueprint("recipes", __name__)


def _extract_ingredients_from_form() -> list[dict]:
    names = request.form.getlist("ing_name")
    quantities = request.form.getlist("ing_qty")
    units = request.form.getlist("ing_unit")
    groups = request.form.getlist("ing_group")
    items: list[dict] = []
    for i, name in enumerate(names):
        if not name.strip():
            continue
        items.append({
            "name": name.strip(),
            "quantity": quantities[i] if i < len(quantities) else "100",
            "unit": units[i] if i < len(units) else "г",
            "category_group": groups[i] if i < len(groups) else "Прочее",
        })
    return items


@recipes_bp.get("/")
def home():
    if g.user is None:
        return redirect(url_for("auth.login"))
    return redirect(url_for("recipes.list_recipes"))


@recipes_bp.get("/recipes")
@login_required
def list_recipes():
    repo = RecipeRepository(get_db())
    categories = repo.list_categories()

    category_id_raw = request.args.get("category_id", "").strip()
    category_id = int(category_id_raw) if category_id_raw.isdigit() else None
    search_q = request.args.get("q", "").strip()
    max_time_raw = request.args.get("max_time", "").strip()
    max_time = int(max_time_raw) if max_time_raw.isdigit() else None
    sort_by = request.args.get("sort", "newest")
    scope = request.args.get("scope", "accessible")

    recipes = repo.list_recipes(
        user_id=g.user["id"], is_admin=(g.user["role"] == "admin"),
        category_id=category_id, search_query=search_q,
        max_time=max_time, sort_by=sort_by, scope=scope,
    )
    return render_template(
        "recipes/list.html", recipes=recipes, categories=categories,
        filters={"category_id": category_id, "q": search_q, "max_time": max_time or "", "sort": sort_by, "scope": scope},
        current_week=get_week_start(),
    )


@recipes_bp.route("/recipes/new", methods=["GET", "POST"])
@login_required
def create_recipe():
    repo = RecipeRepository(get_db())
    svc = RecipeService(repo)
    categories = repo.list_categories()
    known_ingredients = repo.list_ingredients()

    if request.method == "POST":
        ingredients = _extract_ingredients_from_form()
        try:
            recipe_id = svc.create_recipe(g.user, request.form, ingredients)
            flash("Рецепт успешно добавлен в вашу книгу рецептов!", "success")
            return redirect(url_for("recipes.recipe_detail", recipe_id=recipe_id))
        except (RecipeValidationError, DatabaseError) as exc:
            flash(str(exc), "danger")
            return render_template(
                "recipes/form.html", mode="create", recipe=dict(request.form),
                recipe_ingredients=ingredients, categories=categories,
                known_ingredients=known_ingredients, allowed_units=ALLOWED_UNITS,
                ingredient_groups=INGREDIENT_GROUPS,
            ), 400

    return render_template(
        "recipes/form.html", mode="create",
        recipe={"prep_time_min": 25, "servings": 2, "calories_per_serving": 350, "protein_g": 25, "fat_g": 12, "carbs_g": 30},
        recipe_ingredients=[{"name": "", "quantity": 100, "unit": "г", "category_group": "Овощи и зелень"}],
        categories=categories, known_ingredients=known_ingredients,
        allowed_units=ALLOWED_UNITS, ingredient_groups=INGREDIENT_GROUPS,
    )


@recipes_bp.get("/recipes/<int:recipe_id>")
@login_required
def recipe_detail(recipe_id: int):
    repo = RecipeRepository(get_db())
    svc = RecipeService(repo)
    try:
        recipe = svc.get_recipe_for_user(recipe_id, g.user)
    except AccessDeniedError as exc:
        abort(403, description=str(exc))

    if recipe is None:
        abort(404, description="Рецепт не найден.")

    return render_template(
        "recipes/detail.html", recipe=recipe, can_modify=svc.can_modify(recipe, g.user),
        days_ru=DAYS_RU, meal_types_ru=MEAL_TYPES_RU, current_week=get_week_start(),
    )


@recipes_bp.route("/recipes/<int:recipe_id>/edit", methods=["GET", "POST"])
@login_required
def edit_recipe(recipe_id: int):
    repo = RecipeRepository(get_db())
    svc = RecipeService(repo)
    recipe = repo.get_by_id(recipe_id)
    if recipe is None:
        abort(404, description="Рецепт не найден.")
    if not svc.can_modify(recipe, g.user):
        abort(403, description="Вы можете редактировать только собственные рецепты.")

    categories = repo.list_categories()
    known_ingredients = repo.list_ingredients()

    if request.method == "POST":
        ingredients = _extract_ingredients_from_form()
        try:
            svc.update_recipe(recipe_id, g.user, request.form, ingredients)
            flash("Изменения в рецепте сохранены.", "success")
            return redirect(url_for("recipes.recipe_detail", recipe_id=recipe_id))
        except (RecipeValidationError, DatabaseError) as exc:
            flash(str(exc), "danger")
            return render_template(
                "recipes/form.html", mode="edit", recipe=dict(request.form) | {"id": recipe_id},
                recipe_ingredients=ingredients, categories=categories,
                known_ingredients=known_ingredients, allowed_units=ALLOWED_UNITS,
                ingredient_groups=INGREDIENT_GROUPS,
            ), 400
        except AccessDeniedError as exc:
            abort(403, description=str(exc))

    return render_template(
        "recipes/form.html", mode="edit", recipe=recipe,
        recipe_ingredients=recipe["ingredients"], categories=categories,
        known_ingredients=known_ingredients, allowed_units=ALLOWED_UNITS,
        ingredient_groups=INGREDIENT_GROUPS,
    )


@recipes_bp.post("/recipes/<int:recipe_id>/delete")
@login_required
def delete_recipe(recipe_id: int):
    repo = RecipeRepository(get_db())
    svc = RecipeService(repo)
    try:
        svc.delete_recipe(recipe_id, g.user)
        flash("Рецепт удален.", "info")
        return redirect(url_for("recipes.list_recipes"))
    except LookupError as exc:
        abort(404, description=str(exc))
    except AccessDeniedError as exc:
        abort(403, description=str(exc))
    except DatabaseError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("recipes.recipe_detail", recipe_id=recipe_id))


@recipes_bp.get("/ingredients-search")
@login_required
def search_by_ingredients():
    repo = RecipeRepository(get_db())
    svc = RecipeService(repo)
    all_ingredients = repo.list_ingredients()

    raw_query = request.args.get("ingredients", "").strip()
    selected = [x.strip() for x in request.args.getlist("ing") if x.strip()]
    if raw_query:
        for token in raw_query.split(","):
            if token.strip() and token.strip() not in selected:
                selected.append(token.strip())

    require_all = request.args.get("mode", "any") == "all"
    matches = svc.search_by_ingredients(g.user, selected, require_all=require_all) if selected else []

    return render_template(
        "recipes/search_by_ingredients.html", all_ingredients=all_ingredients,
        selected=selected, raw_query=raw_query, require_all=require_all, matches=matches,
    )
