"""Модуль криптографической безопасности, хеширования паролей и валидации."""
from __future__ import annotations

import hmac
import re
import secrets
from werkzeug.security import check_password_hash, generate_password_hash

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁё0-9_.-]{3,50}$")


def hash_password(raw_password: str) -> str:
    """Создает солёный криптографический хеш пароля (PBKDF2-SHA256)."""
    return generate_password_hash(raw_password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password_hash: str, raw_password: str) -> bool:
    """Безопасно проверяет пароль по сохранённому хешу."""
    if not password_hash or not raw_password:
        return False
    return check_password_hash(password_hash, raw_password)


def validate_registration_input(
    username: str,
    email: str,
    password: str,
    password_confirm: str,
) -> list[str]:
    """Проверяет корректность данных регистрации и возвращает список ошибок."""
    errors: list[str] = []
    username = (username or "").strip()
    email = (email or "").strip().lower()

    if not USERNAME_RE.match(username):
        errors.append(
            "Имя пользователя должно содержать от 3 до 50 символов (буквы, цифры, _, ., -)."
        )
    if not EMAIL_RE.match(email):
        errors.append("Укажите корректный адрес электронной почты.")
    if not password or len(password) < 8:
        errors.append("Пароль должен содержать не менее 8 символов.")
    elif not any(ch.isdigit() for ch in password) or not any(ch.isalpha() for ch in password):
        errors.append("Пароль должен содержать хотя бы одну букву и одну цифру.")
    if password != password_confirm:
        errors.append("Пароль и подтверждение пароля не совпадают.")
    return errors


def get_csrf_token() -> str:
    """Генерирует или возвращает текущий CSRF-токен сессии."""
    from flask import session

    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["_csrf_token"] = token
    return token


def verify_csrf_token() -> None:
    """Проверяет CSRF-токен для модифицирующих HTML-форм."""
    from flask import abort, current_app, request, session

    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        # Программный JSON API (/api/v1/*) используется для интеграционных клиентов
        # и дополнительно защищён политикой cookie SameSite=Lax + HttpOnly.
        if request.path.startswith("/api/"):
            return
        expected = session.get("_csrf_token", "")
        received = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        if not expected or not received or not hmac.compare_digest(expected, received):
            abort(403, description="Некорректный или отсутствующий CSRF-токен.")
