"""Интеграционные тесты CRUD рецептов, поиска по ингредиентам и контроля доступа (IDOR)."""
import sqlite3
from tests.conftest import login_as


def _get_private_recipe_id(db_path: str, owner_email: str) -> int:
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT r.id FROM recipes r JOIN users u ON u.id = r.user_id WHERE u.email = ? AND r.is_public = 0 LIMIT 1",
        (owner_email,),
    ).fetchone()
    conn.close()
    assert row is not None
    return int(row[0])


def test_recipe_full_crud_and_validation(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    assert client.post("/api/v1/recipes", json={"title": "A", "category_id": 1, "instructions": "short", "ingredients": []}).status_code == 400
    created = client.post(
        "/api/v1/recipes",
        json={
            "title": "Гречка с индейкой и томатами", "description": "Полезный ужин", "category_id": 2,
            "prep_time_min": 25, "servings": 2, "calories_per_serving": 430,
            "protein_g": 38.0, "fat_g": 9.5, "carbs_g": 45.0,
            "instructions": "Отварите гречку, обжарьте филе индейки с томатами.", "is_public": False,
            "ingredients": [
                {"name": "Филе индейки", "quantity": 300, "unit": "г", "category_group": "Мясо и птица"},
                {"name": "Гречневая крупа", "quantity": 150, "unit": "г", "category_group": "Крупы, макароны и выпечка"},
            ],
        },
    )
    assert created.status_code == 201
    rid = created.get_json()["id"]
    assert "Гречка с индейкой и томатами" in client.get(f"/recipes/{rid}").get_data(as_text=True)
    upd = client.post(
        f"/recipes/{rid}/edit",
        data={
            "title": "Гречка с индейкой (обновленный)", "description": "Обновлено", "category_id": "2",
            "prep_time_min": "30", "servings": "2", "calories_per_serving": "450",
            "protein_g": "40", "fat_g": "10", "carbs_g": "46",
            "instructions": "Отварите гречку и запеките индейку в духовке 20 минут.",
            "ing_name": ["Филе индейки", "Гречневая крупа"], "ing_qty": ["350", "150"],
            "ing_unit": ["г", "г"], "ing_group": ["Мясо и птица", "Крупы, макароны и выпечка"],
        },
        follow_redirects=False,
    )
    assert upd.status_code == 302
    assert client.delete(f"/api/v1/recipes/{rid}").status_code == 200
    assert client.get(f"/api/v1/recipes/{rid}").status_code == 404


def test_idor_user_cannot_access_or_delete_other_users_private_recipe(app, client):
    maria_private_id = _get_private_recipe_id(app.config["DATABASE_PATH"], "maria@mealcraft.local")
    login_as(client, "chef@mealcraft.local", "UserPass123")
    assert client.get(f"/recipes/{maria_private_id}").status_code == 403
    assert client.get(f"/api/v1/recipes/{maria_private_id}").status_code == 403
    assert client.post(f"/recipes/{maria_private_id}/delete").status_code == 403
    assert client.delete(f"/api/v1/recipes/{maria_private_id}").status_code == 403


def test_search_by_ingredients_ranks_results(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    resp = client.get("/ingredients-search?ingredients=куриное филе, брокколи&mode=any")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Куриная грудка с гречкой и брокколи" in body and "Совпадение:" in body


def test_database_foreign_key_error_handled_gracefully(client):
    """Проверяет корректную обработку ошибки внешнего ключа БД (FK violation -> 400 без падения сервера)."""
    login_as(client, "chef@mealcraft.local", "UserPass123")
    resp = client.post(
        "/api/v1/recipes",
        json={
            "title": "Блюдо с несуществующей категорией",
            "category_id": 99999,
            "prep_time_min": 20,
            "servings": 2,
            "calories_per_serving": 300,
            "instructions": "Подробная инструкция приготовления для проверки FK.",
            "ingredients": [{"name": "Картофель", "quantity": 200, "unit": "г"}],
        },
    )
    assert resp.status_code == 400
    payload = resp.get_json()
    assert "error" in payload
