"""Tests for the Frida Excel importer using a synthetic workbook."""

import sqlite3
import pytest
import openpyxl
from pathlib import Path

from foodess.db import init_db
from foodess.frida import import_frida_excel, search_foods, get_food_nutrients


def _make_frida_xlsx(tmp_path: Path) -> Path:
    """Create a minimal synthetic Frida-style Excel workbook."""
    wb = openpyxl.Workbook()

    # --- Main data sheet (first sheet) ---
    ws_data = wb.active
    ws_data.title = "FoodData"
    # Header row: food metadata columns + parameter ID columns
    ws_data.append(["FoodID", "FoodName_DA", "FoodName_EN", "FoodGroupID", 100, 200, 300])
    ws_data.append([1, "Kyllingebryst, rå", "Chicken breast, raw", 1, 31.0, 3.6, 0.0])
    ws_data.append([2, "Pasta, tør", "Pasta, dry", 2, 13.0, 1.5, 75.0])
    ws_data.append([3, "Tomatpuré", "Tomato purée", 2, 1.7, 0.4, 8.0])

    # --- FoodGroup sheet ---
    ws_fg = wb.create_sheet("FoodGroup")
    ws_fg.append(["FoodGroupID", "FoodGroupName"])
    ws_fg.append([1, "Kød og kødprodukter"])
    ws_fg.append([2, "Grøntsager"])

    # --- Parameter sheet ---
    ws_param = wb.create_sheet("Parameter")
    ws_param.append(["ParameterID", "ParameterName_DA", "ParameterName_EN", "Unit", "SortOrder"])
    ws_param.append([100, "Protein",   "Protein",    "g", 10])
    ws_param.append([200, "Fedt",      "Fat",        "g", 20])
    ws_param.append([300, "Kulhydrat", "Carbohydrate", "g", 30])

    xlsx_path = tmp_path / "frida_test.xlsx"
    wb.save(xlsx_path)
    return xlsx_path


@pytest.fixture
def empty_conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    init_db(c)
    yield c
    c.close()


def test_import_frida_excel(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    counts = import_frida_excel(empty_conn, xlsx, frida_version="test-1.0")

    assert counts["foods"] == 3
    assert counts["nutrients"] == 3
    assert counts["groups"] == 2
    assert counts["values"] == 9  # 3 foods × 3 nutrients


def test_import_creates_foods(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)

    foods = empty_conn.execute("SELECT * FROM foods ORDER BY id").fetchall()
    assert len(foods) == 3
    assert foods[0]["name"] == "Kyllingebryst, rå"
    assert foods[0]["name_en"] == "Chicken breast, raw"
    assert foods[1]["food_group_id"] == 2


def test_import_creates_nutrients(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)

    nutrients = empty_conn.execute("SELECT * FROM nutrients ORDER BY id").fetchall()
    assert len(nutrients) == 3
    names = [n["name"] for n in nutrients]
    assert "Protein" in names
    assert "Fedt" in names


def test_import_creates_food_nutrients(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)

    # Chicken breast protein should be 31
    row = empty_conn.execute(
        "SELECT value FROM food_nutrients WHERE food_id=1 AND nutrient_id=100"
    ).fetchone()
    assert row is not None
    assert abs(row["value"] - 31.0) < 0.001


def test_import_replace(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)
    # Import again with replace=True
    counts = import_frida_excel(empty_conn, xlsx, replace=True)
    assert counts["foods"] == 3

    # Should still be 3 foods, not 6
    n = empty_conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    assert n == 3


def test_import_logs(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx, frida_version="test-1.0")
    log = empty_conn.execute("SELECT * FROM frida_import_log").fetchone()
    assert log["version"] == "test-1.0"
    assert log["foods_count"] == 3


def test_search_foods(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)

    results = search_foods(empty_conn, "chicken")
    assert len(results) == 1
    assert results[0]["name_en"] == "Chicken breast, raw"

    results = search_foods(empty_conn, "pasta")
    assert len(results) == 1


def test_get_food_nutrients(empty_conn, tmp_path):
    xlsx = _make_frida_xlsx(tmp_path)
    import_frida_excel(empty_conn, xlsx)

    nutrients = get_food_nutrients(empty_conn, food_id=2)  # Pasta
    by_name = {n["name"]: n for n in nutrients}
    assert abs(by_name["Kulhydrat"]["value"] - 75.0) < 0.001


def test_import_missing_file(empty_conn):
    with pytest.raises(FileNotFoundError):
        import_frida_excel(empty_conn, "/nonexistent/frida.xlsx")
