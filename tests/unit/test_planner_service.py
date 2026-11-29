"""Модульные тесты нормализации единиц измерения и расчетов планировщика."""
from datetime import date
from app.services.planner_service import format_display_quantity, get_week_start, normalize_unit_quantity


def test_get_week_start_returns_monday():
    assert get_week_start(date(2026, 12, 16)) == "2026-12-14"
    assert get_week_start(date(2026, 12, 20)) == "2026-12-14"


def test_normalize_and_format_units():
    assert normalize_unit_quantity(1.25, "кг") == (1250.0, "г")
    assert format_display_quantity(1500.0, "г") == (1.5, "кг")
    assert format_display_quantity(1200.0, "мл") == (1.2, "л")
    assert format_display_quantity(4.0, "шт") == (4, "шт")
