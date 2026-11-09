"""Сервис управления рецептами, проверки прав доступа и поиска блюд по ингредиентам."""
from __future__ import annotations

from app.models.entities import ALLOWED_UNITS
from app.repositories.recipe_repo import RecipeRepository


class RecipeValidationError(Exception):
    """Ошибка валидации данных рецепта."""


class AccessDeniedError(Exception):
    """Ошибка нарушения прав доступа к объекту."""


class RecipeService:
    def __init__(self, repo: RecipeRepository) -> None:
        self.repo = repo

    def can_view(self, recipe: dict, user: dict) -> bool:
        return bool(recipe["is_public"]) or recipe["user_id"] == user["id"] or user["role"] == "admin"

    def can_modify(self, recipe: dict, user: dict) -> bool:
        return recipe["user_id"] == user["id"] or user["role"] == "admin"

    def get_recipe_for_user(self, recipe_id: int, user: dict) -> dict | None:
        recipe = self.repo.get_by_id(recipe_id)
        if recipe is None:
            return None
        if not self.can_view(recipe, user):
            raise AccessDeniedError("Нет доступа к приватному рецепту другого пользователя.")
        return recipe

    def parse_and_validate_recipe(self, form_data: dict, ingredients_list: list[dict]) -> tuple[dict, list[dict]]:
        errors: list[str] = []
        title = str(form_data.get("title", "")).strip()
        description = str(form_data.get("description", "")).strip()
        instructions = str(form_data.get("instructions", "")).strip()

        if len(title) < 3 or len(title) > 120:
            errors.append("Название рецепта должно содержать от 3 до 120 символов.")
        if len(instructions) < 10:
            errors.append("Пошаговые инструкции должны содержать не менее 10 символов.")

        try:
            category_id = int(form_data.get("category_id", 0))
            if category_id <= 0:
                raise ValueError
        except (TypeError, ValueError):
            category_id = 0
            errors.append("Выберите категорию блюда.")

        try:
            prep_time_min = int(form_data.get("prep_time_min", 20))
            if not (1 <= prep_time_min <= 1440):
                raise ValueError
        except (TypeError, ValueError):
            prep_time_min = 20
            errors.append("Время приготовления должно быть от 1 до 1440 минут.")

        try:
            servings = int(form_data.get("servings", 2))
            if not (1 <= servings <= 50):
                raise ValueError
        except (TypeError, ValueError):
            servings = 2
            errors.append("Количество порций должно быть от 1 до 50.")

        try:
            calories = int(form_data.get("calories_per_serving", 0))
            protein = round(float(form_data.get("protein_g", 0)), 1)
            fat = round(float(form_data.get("fat_g", 0)), 1)
            carbs = round(float(form_data.get("carbs_g", 0)), 1)
            if calories < 0 or calories > 5000 or protein < 0 or fat < 0 or carbs < 0:
                raise ValueError
        except (TypeError, ValueError):
            calories, protein, fat, carbs = 0, 0.0, 0.0, 0.0
            errors.append("Некорректные значения КБЖУ (значения не могут быть отрицательными).")

        cleaned_ingredients: list[dict] = []
        for idx, item in enumerate(ingredients_list, start=1):
            name = str(item.get("name", "")).strip()
            unit = str(item.get("unit", "г")).strip()
            group = str(item.get("category_group", "Прочее")).strip() or "Прочее"
            if not name:
                continue
            if len(name) < 2 or len(name) > 80:
                errors.append(f"Ингредиент №{idx}: название должно быть от 2 до 80 символов.")
                continue
            if unit not in ALLOWED_UNITS:
                errors.append(f"Ингредиент «{name}»: недопустимая единица измерения «{unit}».")
                continue
            try:
                qty = float(str(item.get("quantity", "")).replace(",", "."))
                if qty <= 0 or qty > 100000:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"Ингредиент «{name}»: укажите положительное количество.")
                continue
            cleaned_ingredients.append({"name": name, "quantity": round(qty, 2), "unit": unit, "category_group": group})

        if not cleaned_ingredients:
            errors.append("Добавьте хотя бы один ингредиент в рецепт.")

        if errors:
            raise RecipeValidationError(" ".join(errors))

        cleaned_data = {
            "category_id": category_id, "title": title, "description": description,
            "instructions": instructions, "prep_time_min": prep_time_min, "servings": servings,
            "calories_per_serving": calories, "protein_g": protein, "fat_g": fat,
            "carbs_g": carbs, "is_public": bool(form_data.get("is_public")),
        }
        return cleaned_data, cleaned_ingredients

    def create_recipe(self, user: dict, form_data: dict, ingredients_list: list[dict]) -> int:
        cleaned_data, cleaned_ingredients = self.parse_and_validate_recipe(form_data, ingredients_list)
        cleaned_data["user_id"] = user["id"]
        return self.repo.create_recipe(cleaned_data, cleaned_ingredients)

    def update_recipe(self, recipe_id: int, user: dict, form_data: dict, ingredients_list: list[dict]) -> None:
        recipe = self.repo.get_by_id(recipe_id)
        if not recipe:
            raise LookupError("Рецепт не найден.")
        if not self.can_modify(recipe, user):
            raise AccessDeniedError("Вы можете редактировать только собственные рецепты.")
        cleaned_data, cleaned_ingredients = self.parse_and_validate_recipe(form_data, ingredients_list)
        self.repo.update_recipe(recipe_id, cleaned_data, cleaned_ingredients)

    def delete_recipe(self, recipe_id: int, user: dict) -> None:
        recipe = self.repo.get_by_id(recipe_id)
        if not recipe:
            raise LookupError("Рецепт не найден.")
        if not self.can_modify(recipe, user):
            raise AccessDeniedError("Вы можете удалять только собственные рецепты.")
        self.repo.delete_recipe(recipe_id)

    def search_by_ingredients(
        self, user: dict, selected_ingredients: list[str], require_all: bool = False,
    ) -> list[dict]:
        normalized = [s.strip().lower() for s in selected_ingredients if s.strip()]
        if not normalized:
            return []

        accessible = self.repo.list_recipes(
            user_id=user["id"], is_admin=(user["role"] == "admin"), scope="accessible",
        )
        matches: list[dict] = []
        for rec in accessible:
            rec_ing_names = [ing["name"] for ing in rec["ingredients"]]
            rec_ing_low = [n.lower() for n in rec_ing_names]
            matched_names: list[str] = []
            missing_names: list[str] = []

            for orig_name, low_name in zip(rec_ing_names, rec_ing_low):
                if any(q in low_name or low_name in q for q in normalized):
                    matched_names.append(orig_name)
                else:
                    missing_names.append(orig_name)

            if not matched_names:
                continue

            if require_all:
                all_present = all(
                    any(q in low_name or low_name in q for low_name in rec_ing_low)
                    for q in normalized
                )
                if not all_present:
                    continue

            total = max(1, len(rec_ing_names))
            coverage_pct = round((len(matched_names) / total) * 100)
            matches.append({
                "recipe": rec, "matched": matched_names, "missing": missing_names,
                "matched_count": len(matched_names), "total_count": total, "coverage_pct": coverage_pct,
            })

        matches.sort(key=lambda m: (-m["coverage_pct"], -m["matched_count"], m["recipe"]["prep_time_min"]))
        return matches
