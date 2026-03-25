"""Shared fixtures for tests."""

import sqlite3
import pytest
from foodess.db import init_db


@pytest.fixture
def conn():
    """In-memory SQLite connection with schema initialised and sample Frida data."""
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    init_db(c)
    _seed_frida_data(c)
    yield c
    c.close()


def _seed_frida_data(conn):
    """Insert minimal Frida-like data for testing."""
    conn.execute("INSERT INTO food_groups (id, name) VALUES (1, 'Kød og kødprodukter')")
    conn.execute("INSERT INTO food_groups (id, name) VALUES (2, 'Grøntsager')")

    # Nutrients (common ones with Frida-style parameter IDs)
    nutrients = [
        (1,   "Energi, kJ",   "Energy, kJ",   "kJ",  1),
        (2,   "Energi, kcal", "Energy, kcal", "kcal", 2),
        (100, "Protein",    "Protein",    "g",   10),
        (200, "Fedt",       "Fat",        "g",   20),
        (300, "Kulhydrat",  "Carbohydrate", "g", 30),
        (400, "Kostfibre",  "Dietary fibre", "g", 40),
        (500, "Sukker",     "Sugar",      "g",   50),
        (600, "Salt",       "Salt",       "g",   60),
    ]
    conn.executemany(
        "INSERT INTO nutrients (id, name, name_en, unit, sort_order) VALUES (?,?,?,?,?)",
        nutrients,
    )

    # Foods
    conn.execute(
        "INSERT INTO foods (id, name, name_en, food_group_id, frida_version) "
        "VALUES (1, 'Kyllingebryst, rå', 'Chicken breast, raw', 1, 'test')"
    )
    conn.execute(
        "INSERT INTO foods (id, name, name_en, food_group_id, frida_version) "
        "VALUES (2, 'Pasta, tør', 'Pasta, dry', 2, 'test')"
    )
    conn.execute(
        "INSERT INTO foods (id, name, name_en, food_group_id, frida_version) "
        "VALUES (3, 'Tomatpuré', 'Tomato purée', 2, 'test')"
    )

    # Nutrient values per 100 g
    food_nutrients = [
        # (food_id, nutrient_id, value)
        # Chicken breast: ~165 kcal per 100g, 31g protein, 3.6g fat
        (1, 1,   690.0),   # kJ
        (1, 2,   165.0),   # kcal
        (1, 100,  31.0),   # protein
        (1, 200,   3.6),   # fat
        (1, 300,   0.0),   # carbs
        (1, 600,   0.09),  # salt
        # Pasta dry: ~371 kcal, 13g protein, 1.5g fat, 75g carbs
        (2, 1,  1554.0),
        (2, 2,   371.0),
        (2, 100,  13.0),
        (2, 200,   1.5),
        (2, 300,  75.0),
        (2, 400,   3.0),  # fibre
        # Tomato purée: ~38 kcal, 1.7g protein, 0.4g fat, 8g carbs
        (3, 1,   159.0),
        (3, 2,    38.0),
        (3, 100,   1.7),
        (3, 200,   0.4),
        (3, 300,   8.0),
        (3, 400,   2.0),
        (3, 500,   6.0),  # sugar
    ]
    conn.executemany(
        "INSERT INTO food_nutrients (food_id, nutrient_id, value) VALUES (?,?,?)",
        food_nutrients,
    )
    conn.commit()
