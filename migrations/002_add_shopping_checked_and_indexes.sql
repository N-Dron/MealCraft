-- Миграция 002: Таблица отметок списка покупок и индексы производительности
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS shopping_checked (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start TEXT NOT NULL CHECK(length(week_start) = 10),
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    unit TEXT NOT NULL,
    is_checked INTEGER NOT NULL DEFAULT 1 CHECK(is_checked IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, week_start, ingredient_id, unit)
);

CREATE INDEX IF NOT EXISTS idx_recipes_user ON recipes(user_id);
CREATE INDEX IF NOT EXISTS idx_recipes_category ON recipes(category_id);
CREATE INDEX IF NOT EXISTS idx_recipe_ing_recipe ON recipe_ingredients(recipe_id);
CREATE INDEX IF NOT EXISTS idx_recipe_ing_ingredient ON recipe_ingredients(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_meal_plan_user_week ON meal_plan_items(user_id, week_start);
