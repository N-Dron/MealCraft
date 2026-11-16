"""Сервис планирования меню на неделю, расчёта КБЖУ и формирования списка покупок."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from app.models.entities import DAYS_RU, MEAL_TYPES_RU
from app.repositories.meal_plan_repo import MealPlanRepository
from app.repositories.recipe_repo import RecipeRepository
from app.services.recipe_service import AccessDeniedError


class PlannerError(Exception):
    """Ошибка валидации параметров планировщика."""


def get_week_start(target_date: date | None = None) -> str:
    d = target_date or date.today()
    monday = d - timedelta(days=d.weekday())
    return monday.isoformat()


def parse_week_start(week_str: str | None) -> str:
    if not week_str:
        return get_week_start()
    try:
        parsed = date.fromisoformat(week_str.strip())
        return get_week_start(parsed)
    except ValueError:
        return get_week_start()


def normalize_unit_quantity(quantity: float, unit: str) -> tuple[float, str]:
    if unit == "кг":
        return quantity * 1000.0, "г"
    if unit == "л":
        return quantity * 1000.0, "мл"
    return quantity, unit


def format_display_quantity(quantity: float, unit: str) -> tuple[float | int, str]:
    if unit == "г" and quantity >= 1000:
        return round(quantity / 1000.0, 2), "кг"
    if unit == "мл" and quantity >= 1000:
        return round(quantity / 1000.0, 2), "л"
    rounded = round(quantity, 2)
    if rounded == int(rounded):
        rounded = int(rounded)
    return rounded, unit


class PlannerService:
    def __init__(self, plan_repo: MealPlanRepository, recipe_repo: RecipeRepository) -> None:
        self.plan_repo = plan_repo
        self.recipe_repo = recipe_repo

    def get_week_schedule(self, user: dict, week_start: str) -> dict:
        week_iso = parse_week_start(week_start)
        monday = date.fromisoformat(week_iso)
        items = self.plan_repo.list_week_items(user["id"], week_iso)

        days: list[dict] = []
        week_totals = {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0, "meals_count": 0}
        by_day: dict[int, list[dict]] = defaultdict(list)
        for item in items:
            by_day[item["day_of_week"]].append(item)

        for day_num in range(1, 8):
            day_date = monday + timedelta(days=day_num - 1)
            day_items = by_day.get(day_num, [])
            slots = {mt: [] for mt in MEAL_TYPES_RU}
            day_cal, day_p, day_f, day_c = 0, 0.0, 0.0, 0.0

            for it in day_items:
                factor = float(it["servings"])
                it["total_calories"] = round(it["calories_per_serving"] * factor)
                it["total_protein"] = round(it["protein_g"] * factor, 1)
                it["total_fat"] = round(it["fat_g"] * factor, 1)
                it["total_carbs"] = round(it["carbs_g"] * factor, 1)
                slots[it["meal_type"]].append(it)
                day_cal += it["total_calories"]
                day_p += it["total_protein"]
                day_f += it["total_fat"]
                day_c += it["total_carbs"]

            week_totals["calories"] += day_cal
            week_totals["protein"] = round(week_totals["protein"] + day_p, 1)
            week_totals["fat"] = round(week_totals["fat"] + day_f, 1)
            week_totals["carbs"] = round(week_totals["carbs"] + day_c, 1)
            week_totals["meals_count"] += len(day_items)

            goal = max(1, int(user.get("daily_calorie_goal", 2200)))
            days.append({
                "day_num": day_num, "day_name": DAYS_RU[day_num],
                "date_str": day_date.strftime("%d.%m"), "slots": slots,
                "totals": {
                    "calories": day_cal, "protein": round(day_p, 1),
                    "fat": round(day_f, 1), "carbs": round(day_c, 1),
                    "goal_pct": min(150, round((day_cal / goal) * 100)),
                },
            })

        active_days = sum(1 for d in days if d["totals"]["calories"] > 0) or 1
        week_totals["avg_daily_calories"] = round(week_totals["calories"] / active_days)
        week_end = (monday + timedelta(days=6)).strftime("%d.%m.%Y")
        return {
            "week_start": week_iso,
            "week_label": f"{monday.strftime('%d.%m.%Y')} — {week_end}",
            "prev_week": (monday - timedelta(days=7)).isoformat(),
            "next_week": (monday + timedelta(days=7)).isoformat(),
            "days": days,
            "totals": week_totals,
        }

    def add_meal_to_plan(
        self, user: dict, recipe_id: int, week_start: str,
        day_of_week: int, meal_type: str, servings: float, notes: str = "",
    ) -> int:
        recipe = self.recipe_repo.get_by_id(recipe_id)
        if not recipe:
            raise PlannerError("Выбранный рецепт не найден.")
        if not (recipe["is_public"] or recipe["user_id"] == user["id"] or user["role"] == "admin"):
            raise AccessDeniedError("Нельзя добавить в план приватный рецепт другого пользователя.")
        if day_of_week not in DAYS_RU:
            raise PlannerError("Некорректный день недели (допустимо 1–7).")
        if meal_type not in MEAL_TYPES_RU:
            raise PlannerError("Некорректный тип приема пищи.")
        if servings <= 0 or servings > 20:
            raise PlannerError("Количество порций должно быть от 0.5 до 20.")

        week_iso = parse_week_start(week_start)
        return self.plan_repo.add_item(
            user_id=user["id"], recipe_id=recipe_id, week_start=week_iso,
            day_of_week=day_of_week, meal_type=meal_type, servings=round(servings, 2), notes=notes,
        )

    def remove_meal_item(self, item_id: int, user: dict) -> str:
        item = self.plan_repo.get_item_by_id(item_id)
        if not item:
            raise LookupError("Запись меню не найдена.")
        if item["user_id"] != user["id"] and user["role"] != "admin":
            raise AccessDeniedError("Нет прав на удаление записи чужого плана питания.")
        self.plan_repo.delete_item(item_id)
        return item["week_start"]

    def build_shopping_list(self, user: dict, week_start: str) -> dict:
        week_iso = parse_week_start(week_start)
        raw_rows = self.plan_repo.get_week_ingredients_raw(user["id"], week_iso)
        checked_map = self.plan_repo.get_checked_map(user["id"], week_iso)

        aggregated: dict[tuple[int, str], dict] = {}
        for row in raw_rows:
            base_servings = max(1, int(row["recipe_base_servings"]))
            scale = float(row["planned_servings"]) / base_servings
            scaled_qty = float(row["recipe_quantity"]) * scale
            norm_qty, norm_unit = normalize_unit_quantity(scaled_qty, row["unit"])

            key = (int(row["ingredient_id"]), norm_unit)
            if key not in aggregated:
                aggregated[key] = {
                    "ingredient_id": int(row["ingredient_id"]),
                    "name": row["ingredient_name"],
                    "category_group": row["category_group"],
                    "base_unit": norm_unit,
                    "raw_quantity": 0.0,
                    "recipes": set(),
                }
            aggregated[key]["raw_quantity"] += norm_qty
            aggregated[key]["recipes"].add(row["recipe_title"])

        grouped: dict[str, list[dict]] = defaultdict(list)
        total_items, checked_count = 0, 0
        for key, info in aggregated.items():
            disp_qty, disp_unit = format_display_quantity(info["raw_quantity"], info["base_unit"])
            is_checked = checked_map.get(key, False)
            total_items += 1
            if is_checked:
                checked_count += 1
            grouped[info["category_group"]].append({
                "ingredient_id": info["ingredient_id"], "name": info["name"],
                "quantity": disp_qty, "unit": disp_unit, "base_unit": info["base_unit"],
                "recipes": sorted(info["recipes"]), "is_checked": is_checked,
            })

        for grp in grouped:
            grouped[grp].sort(key=lambda x: (x["is_checked"], x["name"]))

        monday = date.fromisoformat(week_iso)
        week_label = f"{monday.strftime('%d.%m.%Y')} — {(monday + timedelta(days=6)).strftime('%d.%m.%Y')}"
        return {
            "week_start": week_iso, "week_label": week_label,
            "groups": dict(sorted(grouped.items())),
            "total_items": total_items, "checked_count": checked_count,
        }
