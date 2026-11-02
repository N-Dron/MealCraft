"""Репозиторий пользователей (параметризованные SQL-запросы)."""
from __future__ import annotations

import sqlite3
from app.db import DatabaseError


class UserRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get_by_id(self, user_id: int) -> dict | None:
        row = self.conn.execute(
            """
            SELECT id, username, email, password_hash, role, is_active,
                   daily_calorie_goal, created_at
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row else None

    def get_by_email_or_username(self, identifier: str) -> dict | None:
        ident = identifier.strip()
        row = self.conn.execute(
            """
            SELECT id, username, email, password_hash, role, is_active,
                   daily_calorie_goal, created_at
            FROM users
            WHERE lower(email) = lower(?) OR lower(username) = lower(?)
            """,
            (ident, ident),
        ).fetchone()
        return dict(row) if row else None

    def exists_username(self, username: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM users WHERE lower(username) = lower(?)",
            (username.strip(),),
        ).fetchone()
        return row is not None

    def exists_email(self, email: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM users WHERE lower(email) = lower(?)",
            (email.strip(),),
        ).fetchone()
        return row is not None

    def create(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: str = "user",
        daily_calorie_goal: int = 2200,
    ) -> int:
        try:
            cur = self.conn.execute(
                """
                INSERT INTO users (username, email, password_hash, role, daily_calorie_goal)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username.strip(), email.strip().lower(), password_hash, role, daily_calorie_goal),
            )
            self.conn.commit()
            return int(cur.lastrowid)
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise DatabaseError("Пользователь с таким логином или email уже существует.") from exc
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError(f"Ошибка при создании пользователя: {exc}") from exc

    def update_profile(self, user_id: int, username: str, daily_calorie_goal: int) -> None:
        try:
            self.conn.execute(
                "UPDATE users SET username = ?, daily_calorie_goal = ? WHERE id = ?",
                (username.strip(), daily_calorie_goal, user_id),
            )
            self.conn.commit()
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise DatabaseError("Это имя пользователя уже занято.") from exc
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось обновить профиль.") from exc

    def update_password(self, user_id: int, new_hash: str) -> None:
        try:
            self.conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (new_hash, user_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Не удалось обновить пароль.") from exc

    def list_all(self) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT u.id, u.username, u.email, u.role, u.is_active,
                   u.daily_calorie_goal, u.created_at,
                   (SELECT COUNT(*) FROM recipes r WHERE r.user_id = u.id) AS recipes_count,
                   (SELECT COUNT(*) FROM meal_plan_items m WHERE m.user_id = u.id) AS plan_items_count
            FROM users u
            ORDER BY u.id ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def set_active_and_role(self, user_id: int, is_active: bool, role: str) -> None:
        try:
            self.conn.execute(
                "UPDATE users SET is_active = ?, role = ? WHERE id = ?",
                (1 if is_active else 0, role, user_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            raise DatabaseError("Ошибка обновления прав пользователя.") from exc
