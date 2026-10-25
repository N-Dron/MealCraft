-- Миграция 001: Базовая схема реляционной БД MealCraft
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE CHECK(length(trim(username)) >= 3 AND length(username) <= 50),
    email TEXT NOT NULL UNIQUE CHECK(instr(email, '@') > 1),
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    daily_calorie_goal INTEGER NOT NULL DEFAULT 2200 CHECK(daily_calorie_goal BETWEEN 800 AND 8000),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) >= 2 AND length(name) <= 60),
    slug TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) >= 2 AND length(name) <= 80),
    default_unit TEXT NOT NULL DEFAULT 'г' CHECK(default_unit IN ('г', 'кг', 'мл', 'л', 'шт', 'ст. л.', 'ч. л.')),
    category_group TEXT NOT NULL DEFAULT 'Прочее',
    kcal_per_100g REAL NOT NULL DEFAULT 0 CHECK(kcal_per_100g >= 0)
);

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    title TEXT NOT NULL CHECK(length(trim(title)) >= 3 AND length(title) <= 120),
    description TEXT NOT NULL DEFAULT '',
    instructions TEXT NOT NULL CHECK(length(trim(instructions)) >= 10),
    prep_time_min INTEGER NOT NULL DEFAULT 20 CHECK(prep_time_min BETWEEN 1 AND 1440),
    servings INTEGER NOT NULL DEFAULT 2 CHECK(servings BETWEEN 1 AND 50),
    calories_per_serving INTEGER NOT NULL DEFAULT 300 CHECK(calories_per_serving BETWEEN 0 AND 5000),
    protein_g REAL NOT NULL DEFAULT 0 CHECK(protein_g >= 0),
    fat_g REAL NOT NULL DEFAULT 0 CHECK(fat_g >= 0),
    carbs_g REAL NOT NULL DEFAULT 0 CHECK(carbs_g >= 0),
    is_public INTEGER NOT NULL DEFAULT 0 CHECK(is_public IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id) ON DELETE RESTRICT,
    quantity REAL NOT NULL CHECK(quantity > 0),
    unit TEXT NOT NULL CHECK(unit IN ('г', 'кг', 'мл', 'л', 'шт', 'ст. л.', 'ч. л.')),
    UNIQUE(recipe_id, ingredient_id)
);

CREATE TABLE IF NOT EXISTS meal_plan_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    week_start TEXT NOT NULL CHECK(length(week_start) = 10),
    day_of_week INTEGER NOT NULL CHECK(day_of_week BETWEEN 1 AND 7),
    meal_type TEXT NOT NULL CHECK(meal_type IN ('breakfast', 'lunch', 'dinner', 'snack')),
    servings REAL NOT NULL DEFAULT 1.0 CHECK(servings > 0 AND servings <= 20),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
