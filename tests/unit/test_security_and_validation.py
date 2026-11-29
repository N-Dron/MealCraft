"""Модульные тесты хеширования паролей и валидации регистрации."""
from app.auth.security import hash_password, validate_registration_input, verify_password


def test_password_hash_is_salted_and_verifiable():
    h1 = hash_password("Secret123")
    h2 = hash_password("Secret123")
    assert h1 != "Secret123" and h1 != h2
    assert verify_password(h1, "Secret123") is True
    assert verify_password(h1, "WrongPass1") is False
    assert verify_password(h1, "") is False


def test_validate_registration_input_accepts_valid_data():
    assert validate_registration_input("ivan_2026", "ivan@example.com", "Pass1234", "Pass1234") == []


def test_validate_registration_input_rejects_bad_fields():
    errors = validate_registration_input("ab", "not-an-email", "weak", "mismatch")
    assert len(errors) >= 4
