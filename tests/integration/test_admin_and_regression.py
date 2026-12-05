"""Тесты ролевой модели (RBAC) и регрессионные тесты исправленных дефектов."""
import sqlite3
from tests.conftest import login_as


def test_admin_panel_rbac(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    assert client.get("/admin/").status_code == 403
    client.post("/logout")
    login_as(client, "admin@mealcraft.local", "AdminPass123")
    resp = client.get("/admin/")
    assert resp.status_code == 200 and "Паста с курицей в сливочно-чесночном соусе" in resp.get_data(as_text=True)


def test_regression_cannot_add_other_user_private_recipe_to_own_plan(app, client):
    conn = sqlite3.connect(app.config["DATABASE_PATH"])
    maria_private_id = conn.execute(
        "SELECT r.id FROM recipes r JOIN users u ON u.id = r.user_id WHERE u.email = 'maria@mealcraft.local' AND r.is_public = 0"
    ).fetchone()[0]
    conn.close()
    login_as(client, "chef@mealcraft.local", "UserPass123")
    resp = client.post("/api/v1/planner", json={"recipe_id": maria_private_id, "day_of_week": 3, "meal_type": "dinner", "servings": 1})
    assert resp.status_code == 403


def test_regression_mixed_grams_and_kilograms_aggregated_into_single_line(client):
    login_as(client, "maria@mealcraft.local", "MariaPass123")
    r1 = client.post("/api/v1/recipes", json={
        "title": "Запеченный картофель", "category_id": 2, "prep_time_min": 35, "servings": 1, "calories_per_serving": 250,
        "instructions": "Нарежьте картофель дольками и запекайте 30 минут.",
        "ingredients": [{"name": "Картофель", "quantity": 600, "unit": "г", "category_group": "Овощи и зелень"}],
    }).get_json()["id"]
    r2 = client.post("/api/v1/recipes", json={
        "title": "Картофельное пюре домашнее", "category_id": 2, "prep_time_min": 25, "servings": 1, "calories_per_serving": 290,
        "instructions": "Отварите картофель до мягкости и разомните.",
        "ingredients": [{"name": "Картофель", "quantity": 0.9, "unit": "кг", "category_group": "Овощи и зелень"}],
    }).get_json()["id"]
    week = "2026-12-28"
    client.post("/api/v1/planner", json={"recipe_id": r1, "week_start": week, "day_of_week": 1, "meal_type": "lunch", "servings": 1})
    client.post("/api/v1/planner", json={"recipe_id": r2, "week_start": week, "day_of_week": 2, "meal_type": "dinner", "servings": 1})
    shop = client.get(f"/api/v1/shopping-list?week={week}").get_json()
    potato_rows = [it for it in shop["groups"]["Овощи и зелень"] if it["name"] == "Картофель"]
    assert len(potato_rows) == 1 and potato_rows[0]["quantity"] == 1.5 and potato_rows[0]["unit"] == "кг"
