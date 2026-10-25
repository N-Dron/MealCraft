"""Предметные модели данных и справочники MealCraft."""
from __future__ import annotations

from dataclasses import dataclass, field

DAYS_RU: dict[int, str] = {
    1: "Понедельник",
    2: "Вторник",
    3: "Среда",
    4: "Четверг",
    5: "Пятница",
    6: "Суббота",
    7: "Воскресенье",
}

MEAL_TYPES_RU: dict[str, str] = {
    "breakfast": "Завтрак",
    "lunch": "Обед",
    "dinner": "Ужин",
    "snack": "Перекус",
}

ALLOWED_UNITS: tuple[str, ...] = ("г", "кг", "мл", "л", "шт", "ст. л.", "ч. л.")

INGREDIENT_GROUPS: tuple[str, ...] = (
    "Мясо и птица",
    "Рыба и морепродукты",
    "Молочные продукты и яйца",
    "Овощи и зелень",
    "Фрукты и ягоды",
    "Крупы, макароны и выпечка",
    "Масла, соусы и специи",
    "Прочее",
)


@dataclass
class User:
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    daily_calorie_goal: int
    created_at: str


@dataclass
class RecipeIngredientItem:
    ingredient_id: int
    name: str
    quantity: float
    unit: str
    category_group: str = "Прочее"


@dataclass
class Recipe:
    id: int
    user_id: int
    author_name: str
    category_id: int
    category_name: str
    title: str
    description: str
    instructions: str
    prep_time_min: int
    servings: int
    calories_per_serving: int
    protein_g: float
    fat_g: float
    carbs_g: float
    is_public: bool
    created_at: str
    updated_at: str
    ingredients: list[RecipeIngredientItem] = field(default_factory=list)
