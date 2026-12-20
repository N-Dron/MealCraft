"""Интеграционные тесты регистрации, входа, выхода и защиты маршрутов."""
import sqlite3
from tests.conftest import login_as


def test_register_success_and_password_hashed_in_db(app, client):
    resp = client.post(
        "/register",
        data={"username": "new_student", "email": "student@vstu.local", "password": "StrongPass99", "password_confirm": "StrongPass99"},
        follow_redirects=False,
    )
    assert resp.status_code == 302 and "/recipes" in resp.headers["Location"]
    conn = sqlite3.connect(app.config["DATABASE_PATH"])
    row = conn.execute("SELECT password_hash, role FROM users WHERE email = ?", ("student@vstu.local",)).fetchone()
    conn.close()
    assert row is not None and row[0] != "StrongPass99" and row[0].startswith("pbkdf2:sha256:") and row[1] == "user"


def test_register_duplicate_email_rejected(client):
    resp = client.post(
        "/register",
        data={"username": "duplicate_user", "email": "chef@mealcraft.local", "password": "StrongPass99", "password_confirm": "StrongPass99"},
    )
    assert resp.status_code == 200 and "уже используется" in resp.get_data(as_text=True)


def test_register_empty_password_rejected(client):
    resp = client.post(
        "/register",
        data={"username": "empty_pw_user", "email": "empty@vstu.local", "password": "", "password_confirm": ""},
    )
    assert resp.status_code == 200 and "не менее 8 символов" in resp.get_data(as_text=True)


def test_login_valid_and_invalid_password(client):
    bad = login_as(client, "chef@mealcraft.local", "WrongPassword1")
    assert bad.status_code == 200 and "Неверный логин или пароль" in bad.get_data(as_text=True)
    ok = login_as(client, "chef@mealcraft.local", "UserPass123")
    assert ok.status_code == 302 and "/recipes" in ok.headers["Location"]


def test_unauthenticated_access_blocked(client):
    html_resp = client.get("/recipes", follow_redirects=False)
    assert html_resp.status_code == 302 and "/login" in html_resp.headers["Location"]
    assert client.get("/api/v1/recipes").status_code == 401


def test_logout_clears_session(client):
    login_as(client, "chef@mealcraft.local", "UserPass123")
    assert client.get("/recipes").status_code == 200
    assert client.post("/logout", follow_redirects=False).status_code == 302
    after = client.get("/recipes", follow_redirects=False)
    assert after.status_code == 302 and "/login" in after.headers["Location"]


def test_csrf_protection_blocks_post_without_token(app):
    """Проверяет, что при включённой CSRF-защите POST-запрос формы без токена отклоняется (403)."""
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        csrf_client = app.test_client()
        # Без csrf_token сервер должен вернуть 403 Forbidden
        blocked = csrf_client.post(
            "/login",
            data={"identifier": "chef@mealcraft.local", "password": "UserPass123"},
        )
        assert blocked.status_code == 403

        # Получаем страницу /login, извлекаем сгенерированный csrf_token и отправляем корректный запрос
        page = csrf_client.get("/login").get_data(as_text=True)
        marker = 'name="csrf_token" value="'
        start = page.index(marker) + len(marker)
        token = page[start : page.index('"', start)]
        allowed = csrf_client.post(
            "/login",
            data={"csrf_token": token, "identifier": "chef@mealcraft.local", "password": "UserPass123"},
            follow_redirects=False,
        )
        assert allowed.status_code == 302
    finally:
        app.config["WTF_CSRF_ENABLED"] = False
