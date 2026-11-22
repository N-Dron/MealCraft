"""Скрипт инициализации и заполнения БД демонстрационными данными."""
from __future__ import annotations

import sqlite3
from app.auth.security import hash_password
from app.config import resolve_sqlite_path
from app.repositories.meal_plan_repo import MealPlanRepository
from app.repositories.recipe_repo import RecipeRepository
from app.repositories.user_repo import UserRepository
from app.services.planner_service import get_week_start
from migrations.migrator import apply_migrations


def seed_database(db_path: str | None = None) -> dict:
    target = db_path or resolve_sqlite_path()
    apply_migrations(target)

    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        user_repo = UserRepository(conn)
        recipe_repo = RecipeRepository(conn)
        plan_repo = MealPlanRepository(conn)

        admin = user_repo.get_by_email_or_username("admin@mealcraft.local")
        admin_id = admin["id"] if admin else user_repo.create("admin", "admin@mealcraft.local", hash_password("AdminPass123"), "admin", 2400)

        demo_user = user_repo.get_by_email_or_username("chef@mealcraft.local")
        user_id = demo_user["id"] if demo_user else user_repo.create("andrey_chef", "chef@mealcraft.local", hash_password("UserPass123"), "user", 2200)

        second_user = user_repo.get_by_email_or_username("maria@mealcraft.local")
        second_id = second_user["id"] if second_user else user_repo.create("maria_fit", "maria@mealcraft.local", hash_password("MariaPass123"), "user", 1850)

        categories_seed = [
            ("Завтраки", "zavtraki", "Питательные утренние блюда для бодрого старта дня"),
            ("Основные блюда", "osnovnye-blyuda", "Сытные горячие блюда из мяса, птицы, рыбы и круп"),
            ("Супы", "supy", "Первые блюда, крем-супы и бульоны"),
            ("Салаты", "salaty", "Свежие овощные и белковые салаты"),
            ("Перекусы", "perekusy", "Быстрые полезные перекусы и смузи"),
            ("Десерты", "deserty", "Домашняя выпечка и полезные десерты"),
        ]
        cat_map: dict[str, int] = {}
        existing_cats = {c["name"]: c["id"] for c in recipe_repo.list_categories()}
        for name, slug, desc in categories_seed:
            cat_map[name] = existing_cats[name] if name in existing_cats else recipe_repo.create_category(name, slug, desc, admin_id)

        if not recipe_repo.list_recipes(user_id=admin_id, is_admin=True):
            recipes_seed = [
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Завтраки"],
                        "title": "Овсянка с бананом, творогом и медом",
                        "description": "Сбалансированный белково-углеводный завтрак за 10 минут.",
                        "instructions": "1. Залейте овсяные хлопья молоком и варите 6 минут на слабом огне.\n2. Нарежьте банан кружочками.\n3. Выложите готовую кашу в тарелку, добавьте мягкий творог, банан и полейте медом.",
                        "prep_time_min": 12, "servings": 2, "calories_per_serving": 410,
                        "protein_g": 21.5, "fat_g": 9.0, "carbs_g": 59.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Овсяные хлопья", "quantity": 120, "unit": "г", "category_group": "Крупы, макароны и выпечка"},
                        {"name": "Молоко 2.5%", "quantity": 350, "unit": "мл", "category_group": "Молочные продукты и яйца"},
                        {"name": "Банан", "quantity": 2, "unit": "шт", "category_group": "Фрукты и ягоды"},
                        {"name": "Творог 5%", "quantity": 150, "unit": "г", "category_group": "Молочные продукты и яйца"},
                        {"name": "Мед", "quantity": 2, "unit": "ч. л.", "category_group": "Масла, соусы и специи"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Основные блюда"],
                        "title": "Куриная грудка с гречкой и брокколи",
                        "description": "Классический высокобелковый обед с хрустящими овощами.",
                        "instructions": "1. Отварите гречку в подсоленной воде (15 минут).\n2. Нарежьте куриное филе полосками, обжарьте на оливковом масле с чесноком и специями 8–10 минут.\n3. Приготовьте брокколи на пару 5 минут и подавайте всё вместе.",
                        "prep_time_min": 25, "servings": 2, "calories_per_serving": 495,
                        "protein_g": 46.0, "fat_g": 11.5, "carbs_g": 49.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Куриное филе", "quantity": 400, "unit": "г", "category_group": "Мясо и птица"},
                        {"name": "Гречневая крупа", "quantity": 160, "unit": "г", "category_group": "Крупы, макароны и выпечка"},
                        {"name": "Брокколи", "quantity": 250, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Оливковое масло", "quantity": 1, "unit": "ст. л.", "category_group": "Масла, соусы и специи"},
                        {"name": "Чеснок", "quantity": 2, "unit": "шт", "category_group": "Овощи и зелень"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Основные блюда"],
                        "title": "Лосось запеченный с рисом и огурцом",
                        "description": "Нежное филе красной рыбы с ароматным рисом басмати.",
                        "instructions": "1. Сбрызните филе лосося лимонным соком, посолите и запекайте при 190°C 18 минут.\n2. Промойте и отварите рис до рассыпчатости.\n3. Подавайте со свежим огурцом и каплей соевого соуса.",
                        "prep_time_min": 30, "servings": 2, "calories_per_serving": 560,
                        "protein_g": 38.0, "fat_g": 22.0, "carbs_g": 51.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Филе лосося", "quantity": 350, "unit": "г", "category_group": "Рыба и морепродукты"},
                        {"name": "Рис басмати", "quantity": 160, "unit": "г", "category_group": "Крупы, макароны и выпечка"},
                        {"name": "Огурец свежий", "quantity": 200, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Лимон", "quantity": 1, "unit": "шт", "category_group": "Фрукты и ягоды"},
                        {"name": "Соевый соус", "quantity": 2, "unit": "ст. л.", "category_group": "Масла, соусы и специи"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Салаты"],
                        "title": "Теплый салат с индейкой, томатами и яйцом",
                        "description": "Легкий ужин с высоким содержанием белка и свежей зеленью.",
                        "instructions": "1. Обжарьте филе индейки до золотистой корочки.\n2. Отварите яйца вкрутую и разрежьте на четвертинки.\n3. Смешайте листья салата, томаты черри, огурец, индейку и заправьте оливковым маслом.",
                        "prep_time_min": 20, "servings": 2, "calories_per_serving": 345,
                        "protein_g": 34.0, "fat_g": 16.5, "carbs_g": 12.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Филе индейки", "quantity": 300, "unit": "г", "category_group": "Мясо и птица"},
                        {"name": "Томаты черри", "quantity": 200, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Огурец свежий", "quantity": 150, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Яйцо куриное", "quantity": 2, "unit": "шт", "category_group": "Молочные продукты и яйца"},
                        {"name": "Оливковое масло", "quantity": 1, "unit": "ст. л.", "category_group": "Масла, соусы и специи"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Супы"],
                        "title": "Крем-суп из брокколи и картофеля со сливками",
                        "description": "Нежный овощной крем-суп с бархатистой текстурой.",
                        "instructions": "1. Нарежьте картофель и лук, пассеруйте лук 3 минуты.\n2. Добавьте брокколи и картофель, залейте водой и варите 15 минут.\n3. Влейте сливки и взбейте блендером до однородности.",
                        "prep_time_min": 25, "servings": 3, "calories_per_serving": 240,
                        "protein_g": 8.5, "fat_g": 11.0, "carbs_g": 26.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Брокколи", "quantity": 400, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Картофель", "quantity": 300, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Лук репчатый", "quantity": 1, "unit": "шт", "category_group": "Овощи и зелень"},
                        {"name": "Сливки 10%", "quantity": 200, "unit": "мл", "category_group": "Молочные продукты и яйца"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Завтраки"],
                        "title": "Омлет со шпинатом, томатами и сыром",
                        "description": "Пышный белковый омлет на сковороде за 10 минут.",
                        "instructions": "1. Взбейте яйца с молоком и щепоткой соли.\n2. Прогрейте шпинат и половинки черри на сковороде 2 минуты.\n3. Вылейте яичную смесь, посыпьте тертым сыром и готовьте под крышкой 5 минут.",
                        "prep_time_min": 10, "servings": 1, "calories_per_serving": 365,
                        "protein_g": 25.0, "fat_g": 24.5, "carbs_g": 8.0, "is_public": False,
                    },
                    "ingredients": [
                        {"name": "Яйцо куриное", "quantity": 3, "unit": "шт", "category_group": "Молочные продукты и яйца"},
                        {"name": "Молоко 2.5%", "quantity": 60, "unit": "мл", "category_group": "Молочные продукты и яйца"},
                        {"name": "Томаты черри", "quantity": 80, "unit": "г", "category_group": "Овощи и зелень"},
                        {"name": "Сыр твердый", "quantity": 35, "unit": "г", "category_group": "Молочные продукты и яйца"},
                        {"name": "Шпинат свежий", "quantity": 40, "unit": "г", "category_group": "Овощи и зелень"},
                    ],
                },
                {
                    "data": {
                        "user_id": user_id, "category_id": cat_map["Перекусы"],
                        "title": "Творожный боул с бананом и грецким орехом",
                        "description": "Быстрый перекус без термической обработки.",
                        "instructions": "1. Выложите творог в глубокую миску и слегка перемешайте с медом.\n2. Добавьте дольки банана и измельченные грецкие орехи.",
                        "prep_time_min": 5, "servings": 1, "calories_per_serving": 310,
                        "protein_g": 22.0, "fat_g": 12.0, "carbs_g": 29.0, "is_public": True,
                    },
                    "ingredients": [
                        {"name": "Творог 5%", "quantity": 180, "unit": "г", "category_group": "Молочные продукты и яйца"},
                        {"name": "Банан", "quantity": 1, "unit": "шт", "category_group": "Фрукты и ягоды"},
                        {"name": "Грецкий орех", "quantity": 20, "unit": "г", "category_group": "Прочее"},
                        {"name": "Мед", "quantity": 1, "unit": "ч. л.", "category_group": "Масла, соусы и специи"},
                    ],
                },
                {
                    "data": {
                        "user_id": second_id, "category_id": cat_map["Основные блюда"],
                        "title": "Паста с курицей в сливочно-чесночном соусе",
                        "description": "Домашний рецепт Марии (приватный рецепт для проверки прав доступа).",
                        "instructions": "1. Отварите пасту до состояния аль денте.\n2. Обжарьте куриное филе с чесноком, влейте сливки и добавьте тертый сыр.\n3. Перемешайте пасту с соусом и прогрейте 2 минуты.",
                        "prep_time_min": 20, "servings": 2, "calories_per_serving": 590,
                        "protein_g": 36.0, "fat_g": 21.0, "carbs_g": 62.0, "is_public": False,
                    },
                    "ingredients": [
                        {"name": "Куриное филе", "quantity": 300, "unit": "г", "category_group": "Мясо и птица"},
                        {"name": "Макароны из твердых сортов", "quantity": 180, "unit": "г", "category_group": "Крупы, макароны и выпечка"},
                        {"name": "Сливки 10%", "quantity": 150, "unit": "мл", "category_group": "Молочные продукты и яйца"},
                        {"name": "Сыр твердый", "quantity": 50, "unit": "г", "category_group": "Молочные продукты и яйца"},
                        {"name": "Чеснок", "quantity": 2, "unit": "шт", "category_group": "Овощи и зелень"},
                    ],
                },
            ]
            created_ids = [recipe_repo.create_recipe(item["data"], item["ingredients"]) for item in recipes_seed]

            week_iso = get_week_start()
            demo_plan = [
                (1, "breakfast", created_ids[0], 1.0, "С кофе без сахара"),
                (1, "lunch", created_ids[1], 1.5, "Основной прием"),
                (1, "snack", created_ids[6], 1.0, ""),
                (1, "dinner", created_ids[3], 1.0, "Легкий белковый ужин"),
                (2, "breakfast", created_ids[5], 1.0, ""),
                (2, "lunch", created_ids[2], 1.0, ""),
                (2, "dinner", created_ids[4], 1.5, "С цельнозерновым хлебом"),
                (3, "breakfast", created_ids[0], 1.0, ""),
                (3, "lunch", created_ids[1], 1.5, ""),
                (3, "dinner", created_ids[3], 1.0, ""),
                (4, "breakfast", created_ids[5], 1.0, ""),
                (4, "lunch", created_ids[2], 1.0, ""),
                (4, "snack", created_ids[6], 1.0, ""),
                (5, "breakfast", created_ids[0], 1.0, ""),
                (5, "lunch", created_ids[4], 1.0, ""),
                (5, "dinner", created_ids[1], 1.0, ""),
                (6, "breakfast", created_ids[5], 1.0, ""),
                (6, "lunch", created_ids[2], 1.5, ""),
                (7, "breakfast", created_ids[0], 1.0, ""),
                (7, "dinner", created_ids[3], 1.5, ""),
            ]
            for day_num, mtype, rid, serv, note in demo_plan:
                plan_repo.add_item(user_id, rid, week_iso, day_num, mtype, serv, note)

        return {"admin_id": admin_id, "user_id": user_id, "second_id": second_id}
    finally:
        conn.close()


if __name__ == "__main__":
    info = seed_database()
    print("Демонстрационные данные MealCraft успешно загружены:", info)
