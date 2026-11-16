"""Репозиторий меню на неделю и отметок списка покупок."""
from __future__ import annotations

import sqlite3
from app.db import DatabaseError


class MealPlanRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def list_week_items(self, user_id: int, week_start: str) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT mp.id, mp.user_id, mp.recipe_id, mp.week_start, mp.day_of_week,
                   mp.meal_type, mp.servings, mp.notes,
                   r.title AS recipe_title, r.prep_time_min,
                   r.servings AS recipe_base_servings,
                   r.calories_per_serving, r.protein_g, r.fat_g, r.carbs_g,
                   c.name AS category_name
            FROM meal_plan_items mp
            JOIN recipes r ON r.id = mp.recipe_id
            JOIN categories c ON c.id = r.category_id
            WHERE mp.user_id = ? AND mp.week_start = ?
            ORDER BY mp.day_of_week ASC,
                     CASE mp.meal_type
                         WHEN 'breakfast' THEN 1
                         WHEN 'lunch' THEN 2
                         WHEN 'dinner' THEN 3
                         ELSE 4
                     END ASC,
                     mp.id ASC
            """,
            (user_id, week_start),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_item_by_id(self, item_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM meal_plan_items WHERE id = ?", (item_id,)).fetchone()
        return dict(row) if row else None

    def add_item(
        self, user_id: int, recipe_id: int, week_start: str,
        day_of_week: int, meal_type: str, servings: float, notes: str = "",
    ) -> int:
        try:
            cur = self.conn.execute(
                """
                INSERT INTO meal_plan_items (
                    user_id, recipe_id, week_start, day_of_week, meal_type, servings, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, recipe_id, week_start, day_of_week, meal_type, servings, notes.strip()),
            )
            self.conn.commit()
            return int(cur.lastrowid)
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError(f"Не удалось добавить блюдо в меню: {exc}") from exc

    def delete_item(self, item_id: int) -> None:
        try:
            self.conn.execute("DELETE FROM meal_plan_items WHERE id = ?", (item_id,))
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось удалить запись из меню.") from exc

    def clear_week(self, user_id: int, week_start: str) -> int:
        try:
            cur = self.conn.execute(
                "DELETE FROM meal_plan_items WHERE user_id = ? AND week_start = ?",
                (user_id, week_start),
            )
            self.conn.execute(
                "DELETE FROM shopping_checked WHERE user_id = ? AND week_start = ?",
                (user_id, week_start),
            )
            self.conn.commit()
            return int(cur.rowcount)
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось очистить меню недели.") from exc

    def get_week_ingredients_raw(self, user_id: int, week_start: str) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT i.id AS ingredient_id, i.name AS ingredient_name, i.category_group,
                   ri.quantity AS recipe_quantity, ri.unit,
                   r.servings AS recipe_base_servings,
                   mp.servings AS planned_servings,
                   r.title AS recipe_title
            FROM meal_plan_items mp
            JOIN recipes r ON r.id = mp.recipe_id
            JOIN recipe_ingredients ri ON ri.recipe_id = r.id
            JOIN ingredients i ON i.id = ri.ingredient_id
            WHERE mp.user_id = ? AND mp.week_start = ?
            ORDER BY i.category_group ASC, i.name ASC
            """,
            (user_id, week_start),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_checked_map(self, user_id: int, week_start: str) -> dict[tuple[int, str], bool]:
        rows = self.conn.execute(
            "SELECT ingredient_id, unit, is_checked FROM shopping_checked WHERE user_id = ? AND week_start = ?",
            (user_id, week_start),
        ).fetchall()
        return {(int(r["ingredient_id"]), r["unit"]): bool(r["is_checked"]) for r in rows}

    def toggle_checked(self, user_id: int, week_start: str, ingredient_id: int, unit: str) -> bool:
        row = self.conn.execute(
            """
            SELECT is_checked FROM shopping_checked
            WHERE user_id = ? AND week_start = ? AND ingredient_id = ? AND unit = ?
            """,
            (user_id, week_start, ingredient_id, unit),
        ).fetchone()
        new_state = 0 if (row and row["is_checked"]) else 1
        try:
            self.conn.execute(
                """
                INSERT INTO shopping_checked (user_id, week_start, ingredient_id, unit, is_checked)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, week_start, ingredient_id, unit)
                DO UPDATE SET is_checked = excluded.is_checked, updated_at = datetime('now')
                """,
                (user_id, week_start, ingredient_id, unit, new_state),
            )
            self.conn.commit()
            return bool(new_state)
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Ошибка обновления отметки покупки.") from exc
