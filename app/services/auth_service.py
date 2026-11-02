"""Сервис аутентификации, регистрации и управления профилем пользователей."""
from __future__ import annotations

from app.auth.security import hash_password, validate_registration_input, verify_password
from app.repositories.user_repo import UserRepository


class AuthError(Exception):
    """Бизнес-исключение аутентификации и валидации."""


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def register_user(self, username: str, email: str, password: str, password_confirm: str) -> dict:
        errors = validate_registration_input(username, email, password, password_confirm)
        if errors:
            raise AuthError(" ".join(errors))

        clean_username = username.strip()
        clean_email = email.strip().lower()

        if self.user_repo.exists_username(clean_username):
            raise AuthError("Пользователь с таким именем уже зарегистрирован.")
        if self.user_repo.exists_email(clean_email):
            raise AuthError("Этот адрес электронной почты уже используется.")

        pw_hash = hash_password(password)
        user_id = self.user_repo.create(
            username=clean_username, email=clean_email, password_hash=pw_hash, role="user",
        )
        return self.user_repo.get_by_id(user_id)

    def authenticate(self, identifier: str, password: str) -> dict:
        if not identifier or not identifier.strip() or not password:
            raise AuthError("Введите логин (или email) и пароль.")

        user = self.user_repo.get_by_email_or_username(identifier)
        if not user or not verify_password(user["password_hash"], password):
            raise AuthError("Неверный логин или пароль.")

        if not user["is_active"]:
            raise AuthError("Учетная запись заблокирована администратором.")

        return user

    def update_profile(self, user_id: int, username: str, daily_calorie_goal: int) -> None:
        clean_name = (username or "").strip()
        if len(clean_name) < 3 or len(clean_name) > 50:
            raise AuthError("Имя пользователя должно быть от 3 до 50 символов.")
        if not (800 <= daily_calorie_goal <= 8000):
            raise AuthError("Дневная норма калорий должна быть в диапазоне от 800 до 8000 ккал.")
        self.user_repo.update_profile(user_id, clean_name, daily_calorie_goal)

    def change_password(self, user_id: int, current_password: str, new_password: str, confirm_password: str) -> None:
        user = self.user_repo.get_by_id(user_id)
        if not user or not verify_password(user["password_hash"], current_password):
            raise AuthError("Текущий пароль указан неверно.")
        if len(new_password) < 8 or not any(c.isdigit() for c in new_password) or not any(c.isalpha() for c in new_password):
            raise AuthError("Новый пароль должен содержать минимум 8 символов, включая буквы и цифры.")
        if new_password != confirm_password:
            raise AuthError("Новые пароли не совпадают.")
        self.user_repo.update_password(user_id, hash_password(new_password))
