"""Декораторы контроля аутентификации и ролевого доступа (RBAC)."""
from __future__ import annotations

from functools import wraps
from flask import abort, flash, g, jsonify, redirect, request, url_for


def login_required(view):
    """Ограничивает доступ только для авторизованных активных пользователей."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            if request.path.startswith("/api/"):
                return jsonify(error="Требуется авторизация."), 401
            flash("Для доступа к разделу необходимо войти в систему.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if not g.user["is_active"]:
            if request.path.startswith("/api/"):
                return jsonify(error="Учетная запись деактивирована."), 403
            abort(403, description="Учетная запись заблокирована администратором.")
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Ограничивает доступ только для пользователей с ролью admin."""
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            if request.path.startswith("/api/"):
                return jsonify(error="Недостаточно прав доступа."), 403
            abort(403, description="Доступ разрешен только администраторам.")
        return view(*args, **kwargs)

    return wrapped
