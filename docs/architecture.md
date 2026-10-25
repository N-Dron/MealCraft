# Архитектура веб-приложения MealCraft

## 1. Многослойная архитектура (Layered Monolith)
1. **Слой представления:** шаблоны Jinja2 (`app/templates/`), автономные CSS3 и JS (`app/static/`).
2. **Слой маршрутизации:** 5 модулей Flask Blueprint (`auth_routes`, `recipe_routes`, `planner_routes`, `admin_routes`, `api_routes`).
3. **Слой бизнес-логики:** `AuthService`, `RecipeService`, `PlannerService`.
4. **Слой доступа к данным:** `UserRepository`, `RecipeRepository`, `MealPlanRepository` (параметризованный SQL).
5. **Слой хранения:** SQLite 3 (`PRAGMA foreign_keys = ON`), 7 таблиц + таблица `schema_migrations`.

## 2. ER-диаграмма базы данных (Mermaid)
```mermaid
erDiagram
    USERS ||--o{ RECIPES : creates
    USERS ||--o{ MEAL_PLAN_ITEMS : schedules
    USERS ||--o{ SHOPPING_CHECKED : marks
    USERS ||--o{ CATEGORIES : manages
    CATEGORIES ||--o{ RECIPES : classifies
    RECIPES ||--o{ RECIPE_INGREDIENTS : contains
    INGREDIENTS ||--o{ RECIPE_INGREDIENTS : used_in
    RECIPES ||--o{ MEAL_PLAN_ITEMS : planned_as
    INGREDIENTS ||--o{ SHOPPING_CHECKED : checked_item
```

## 3. Аутентификация и безопасность
- Хеширование паролей: `pbkdf2:sha256` с 16-байтной солью (`werkzeug.security`).
- Подписанная серверная cookie-сессия (`HttpOnly`, `SameSite=Lax`), ключ в `.env`.
- Серверная проверка статуса `is_active` и роли в `before_request`, защита HTML-форм CSRF-токеном.
