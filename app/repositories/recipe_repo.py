"""Репозиторий рецептов, категорий и справочника ингредиентов."""
from __future__ import annotations

import sqlite3
from app.db import DatabaseError


class RecipeRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def list_categories(self) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT c.id, c.name, c.slug, c.description,
                   COUNT(r.id) AS recipes_count
            FROM categories c
            LEFT JOIN recipes r ON r.category_id = c.id
            GROUP BY c.id
            ORDER BY c.name ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def create_category(self, name: str, slug: str, description: str, created_by: int) -> int:
        try:
            cur = self.conn.execute(
                "INSERT INTO categories (name, slug, description, created_by) VALUES (?, ?, ?, ?)",
                (name.strip(), slug.strip().lower(), description.strip(), created_by),
            )
            self.conn.commit()
            return int(cur.lastrowid)
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise DatabaseError("Категория с таким названием уже существует.") from exc

    def list_ingredients(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, default_unit, category_group, kcal_per_100g FROM ingredients ORDER BY name ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_or_create_ingredient(
        self,
        name: str,
        default_unit: str = "г",
        category_group: str = "Прочее",
        kcal_per_100g: float = 0.0,
    ) -> int:
        clean_name = name.strip()
        row = self.conn.execute(
            "SELECT id FROM ingredients WHERE lower(name) = lower(?)",
            (clean_name,),
        ).fetchone()
        if row:
            return int(row["id"])
        try:
            cur = self.conn.execute(
                """
                INSERT INTO ingredients (name, default_unit, category_group, kcal_per_100g)
                VALUES (?, ?, ?, ?)
                """,
                (clean_name, default_unit, category_group, kcal_per_100g),
            )
            return int(cur.lastrowid)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Ошибка сохранения ингредиента '{clean_name}': {exc}") from exc

    def list_recipes(
        self,
        user_id: int,
        is_admin: bool = False,
        category_id: int | None = None,
        search_query: str = "",
        max_time: int | None = None,
        sort_by: str = "newest",
        scope: str = "accessible",
    ) -> list[dict]:
        clauses: list[str] = []
        params: list[object] = []

        if scope == "mine":
            clauses.append("r.user_id = ?")
            params.append(user_id)
        elif not is_admin:
            clauses.append("(r.user_id = ? OR r.is_public = 1)")
            params.append(user_id)

        if category_id:
            clauses.append("r.category_id = ?")
            params.append(category_id)

        if search_query.strip():
            like = f"%{search_query.strip().lower()}%"
            clauses.append(
                """
                (lower(r.title) LIKE ? OR lower(r.description) LIKE ? OR EXISTS (
                    SELECT 1 FROM recipe_ingredients ri
                    JOIN ingredients i ON i.id = ri.ingredient_id
                    WHERE ri.recipe_id = r.id AND lower(i.name) LIKE ?
                ))
                """
            )
            params.extend([like, like, like])

        if max_time is not None and max_time > 0:
            clauses.append("r.prep_time_min <= ?")
            params.append(max_time)

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        order_map = {
            "newest": "r.created_at DESC, r.id DESC",
            "calories_asc": "r.calories_per_serving ASC, r.title ASC",
            "calories_desc": "r.calories_per_serving DESC, r.title ASC",
            "time_asc": "r.prep_time_min ASC, r.title ASC",
            "protein_desc": "r.protein_g DESC, r.title ASC",
            "title_asc": "r.title ASC",
        }
        order_sql = order_map.get(sort_by, order_map["newest"])

        rows = self.conn.execute(
            f"""
            SELECT r.*, c.name AS category_name, u.username AS author_name,
                   (SELECT COUNT(*) FROM recipe_ingredients ri WHERE ri.recipe_id = r.id) AS ingredients_count
            FROM recipes r
            JOIN categories c ON c.id = r.category_id
            JOIN users u ON u.id = r.user_id
            {where_sql}
            ORDER BY {order_sql}
            """,
            params,
        ).fetchall()
        recipes = [dict(r) for r in rows]
        for rec in recipes:
            rec["ingredients"] = self.get_recipe_ingredients(rec["id"])
        return recipes

    def get_by_id(self, recipe_id: int) -> dict | None:
        row = self.conn.execute(
            """
            SELECT r.*, c.name AS category_name, u.username AS author_name
            FROM recipes r
            JOIN categories c ON c.id = r.category_id
            JOIN users u ON u.id = r.user_id
            WHERE r.id = ?
            """,
            (recipe_id,),
        ).fetchone()
        if not row:
            return None
        recipe = dict(row)
        recipe["ingredients"] = self.get_recipe_ingredients(recipe_id)
        return recipe

    def get_recipe_ingredients(self, recipe_id: int) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT ri.ingredient_id, i.name, ri.quantity, ri.unit, i.category_group
            FROM recipe_ingredients ri
            JOIN ingredients i ON i.id = ri.ingredient_id
            WHERE ri.recipe_id = ?
            ORDER BY i.name ASC
            """,
            (recipe_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def create_recipe(self, data: dict, ingredients: list[dict]) -> int:
        try:
            cur = self.conn.execute(
                """
                INSERT INTO recipes (
                    user_id, category_id, title, description, instructions,
                    prep_time_min, servings, calories_per_serving,
                    protein_g, fat_g, carbs_g, is_public
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["user_id"], data["category_id"], data["title"], data["description"],
                    data["instructions"], data["prep_time_min"], data["servings"],
                    data["calories_per_serving"], data["protein_g"], data["fat_g"],
                    data["carbs_g"], 1 if data.get("is_public") else 0,
                ),
            )
            recipe_id = int(cur.lastrowid)
            self._replace_ingredients(recipe_id, ingredients)
            self.conn.commit()
            return recipe_id
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise DatabaseError("Ошибка целостности данных: указана несуществующая категория или некорректные параметры.") from exc
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось сохранить рецепт из-за внутренней ошибки базы данных.") from exc

    def update_recipe(self, recipe_id: int, data: dict, ingredients: list[dict]) -> None:
        try:
            self.conn.execute(
                """
                UPDATE recipes
                SET category_id = ?, title = ?, description = ?, instructions = ?,
                    prep_time_min = ?, servings = ?, calories_per_serving = ?,
                    protein_g = ?, fat_g = ?, carbs_g = ?, is_public = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (
                    data["category_id"], data["title"], data["description"], data["instructions"],
                    data["prep_time_min"], data["servings"], data["calories_per_serving"],
                    data["protein_g"], data["fat_g"], data["carbs_g"],
                    1 if data.get("is_public") else 0, recipe_id,
                ),
            )
            self._replace_ingredients(recipe_id, ingredients)
            self.conn.commit()
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise DatabaseError("Ошибка целостности данных при обновлении рецепта.") from exc
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось обновить рецепт из-за внутренней ошибки базы данных.") from exc

    def _replace_ingredients(self, recipe_id: int, ingredients: list[dict]) -> None:
        self.conn.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ?", (recipe_id,))
        seen_ids: set[int] = set()
        for item in ingredients:
            ing_id = self.get_or_create_ingredient(
                name=item["name"],
                default_unit=item["unit"],
                category_group=item.get("category_group", "Прочее"),
            )
            if ing_id in seen_ids:
                continue
            seen_ids.add(ing_id)
            self.conn.execute(
                "INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit) VALUES (?, ?, ?, ?)",
                (recipe_id, ing_id, item["quantity"], item["unit"]),
            )

    def delete_recipe(self, recipe_id: int) -> None:
        try:
            self.conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError(f"Не удалось удалить рецепт: {exc}") from exc
