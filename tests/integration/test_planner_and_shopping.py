"""Интеграционные тесты недельного меню и генерации списка покупок."""
from tests.conftest import login_as


def test_weekly_plan_and_shopping_list_aggregation(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    assert "Планировщик меню на неделю" in client.get("/planner").get_data(as_text=True)
    data = client.get("/api/v1/shopping-list").get_json()
    assert data["total_items"] > 0 and "Мясо и птица" in data["groups"]


def test_cannot_delete_other_users_plan_item(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    add = client.post("/api/v1/planner", json={"recipe_id": 1, "day_of_week": 1, "meal_type": "breakfast", "servings": 1})
    assert add.status_code == 201
    item_id = add.get_json()["id"]
    client.post("/logout")
    login_as(client, "maria@mealcraft.local", "MariaPass123")
    assert client.post(f"/planner/{item_id}/delete").status_code == 403
