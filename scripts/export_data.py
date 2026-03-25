"""
Export sample Foodess data to JSON for the static frontend.

Generates docs/data/foods.json with demo foods, nutrient values, and recipes.
Run with:  python scripts/export_data.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

# Make sure the foodess package is importable from the repo root.
sys.path.insert(0, str(Path(__file__).parent.parent))

from foodess.db import init_db
from foodess.frida import search_foods
from foodess.nutrition import calculate_food_nutrition, calculate_recipe_nutrition
from foodess.recipes import (
    add_ingredient,
    create_recipe,
    list_ingredients,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    init_db(conn)
    return conn


def _seed(conn: sqlite3.Connection) -> None:
    """Insert a representative sample of Frida-style data."""

    conn.executemany(
        "INSERT INTO food_groups (id, name) VALUES (?,?)",
        [
            (1, "Kød og fjerkræ"),
            (2, "Kornprodukter og brød"),
            (3, "Grøntsager"),
            (4, "Mælk og mælkeprodukter"),
            (5, "Fisk og skaldyr"),
        ],
    )

    nutrients = [
        (1,   "Energi, kJ",      "Energy, kJ",          "kJ",  1),
        (2,   "Energi, kcal",    "Energy, kcal",         "kcal", 2),
        (100, "Protein",         "Protein",              "g",  10),
        (200, "Fedt",            "Fat",                  "g",  20),
        (300, "Kulhydrat",       "Carbohydrate",         "g",  30),
        (400, "Kostfibre",       "Dietary fibre",        "g",  40),
        (500, "Sukker",          "Sugar",                "g",  50),
        (600, "Salt",            "Salt",                 "g",  60),
        (700, "Mættet fedt",     "Saturated fat",        "g",  70),
        (800, "Enumættet fedt",  "Monounsaturated fat",  "g",  80),
        (900, "Flerumættet fedt","Polyunsaturated fat",  "g",  90),
    ]
    conn.executemany(
        "INSERT INTO nutrients (id, name, name_en, unit, sort_order) VALUES (?,?,?,?,?)",
        nutrients,
    )

    # Foods (per 100 g)
    foods = [
        (1, "Kyllingebryst, rå",      "Chicken breast, raw",      1, "demo"),
        (2, "Pasta, tør",             "Pasta, dry",               2, "demo"),
        (3, "Tomatpuré",              "Tomato purée",             3, "demo"),
        (4, "Oksekød, hakket, 8-12%", "Beef, minced, 8-12% fat",  1, "demo"),
        (5, "Løg, rå",                "Onion, raw",               3, "demo"),
        (6, "Mozzarella",             "Mozzarella",               4, "demo"),
        (7, "Laks, rå",               "Salmon, raw",              5, "demo"),
        (8, "Ris, hvid, tør",         "Rice, white, dry",         2, "demo"),
        (9, "Broccoli, rå",           "Broccoli, raw",            3, "demo"),
        (10,"Æg, helt, rå",           "Egg, whole, raw",          4, "demo"),
    ]
    conn.executemany(
        "INSERT INTO foods (id, name, name_en, food_group_id, frida_version) VALUES (?,?,?,?,?)",
        foods,
    )

    # Nutrient values per 100 g
    # fmt: off
    food_nutrients = [
        # Chicken breast (1)
        (1,   1,  690.0), (1,   2, 165.0),
        (1, 100,   31.0), (1, 200,   3.6), (1, 300,  0.0),
        (1, 400,    0.0), (1, 500,   0.0), (1, 600,  0.09),
        (1, 700,    1.0), (1, 800,   1.4), (1, 900,  0.6),
        # Pasta dry (2)
        (2,   1, 1554.0), (2,   2, 371.0),
        (2, 100,   13.0), (2, 200,   1.5), (2, 300, 75.0),
        (2, 400,    3.0), (2, 500,   1.0), (2, 600,  0.01),
        (2, 700,    0.3), (2, 800,   0.3), (2, 900,  0.6),
        # Tomato purée (3)
        (3,   1,  159.0), (3,   2,  38.0),
        (3, 100,    1.7), (3, 200,   0.4), (3, 300,  8.0),
        (3, 400,    2.0), (3, 500,   6.0), (3, 600,  0.02),
        (3, 700,    0.1), (3, 800,   0.1), (3, 900,  0.2),
        # Beef minced (4)
        (4,   1,  800.0), (4,   2, 191.0),
        (4, 100,   19.0), (4, 200,  12.0), (4, 300,  0.0),
        (4, 400,    0.0), (4, 500,   0.0), (4, 600,  0.1),
        (4, 700,    5.0), (4, 800,   4.5), (4, 900,  0.7),
        # Onion raw (5)
        (5,   1,  167.0), (5,   2,  40.0),
        (5, 100,    1.1), (5, 200,   0.1), (5, 300,  9.3),
        (5, 400,    1.7), (5, 500,   4.3), (5, 600,  0.0),
        (5, 700,    0.0), (5, 800,   0.0), (5, 900,  0.0),
        # Mozzarella (6)
        (6,   1, 1100.0), (6,   2, 263.0),
        (6, 100,   18.0), (6, 200,  20.0), (6, 300,  2.0),
        (6, 400,    0.0), (6, 500,   1.0), (6, 600,  0.5),
        (6, 700,   13.0), (6, 800,   5.5), (6, 900,  0.7),
        # Salmon raw (7)
        (7,   1,  795.0), (7,   2, 190.0),
        (7, 100,   20.0), (7, 200,  12.0), (7, 300,  0.0),
        (7, 400,    0.0), (7, 500,   0.0), (7, 600,  0.08),
        (7, 700,    2.5), (7, 800,   4.5), (7, 900,  3.0),
        # Rice white dry (8)
        (8,   1, 1480.0), (8,   2, 352.0),
        (8, 100,    7.0), (8, 200,   0.7), (8, 300, 79.0),
        (8, 400,    0.4), (8, 500,   0.1), (8, 600,  0.01),
        (8, 700,    0.2), (8, 800,   0.2), (8, 900,  0.2),
        # Broccoli raw (9)
        (9,   1,  142.0), (9,   2,  34.0),
        (9, 100,    3.7), (9, 200,   0.4), (9, 300,  4.0),
        (9, 400,    2.6), (9, 500,   1.7), (9, 600,  0.05),
        (9, 700,    0.1), (9, 800,   0.0), (9, 900,  0.1),
        # Egg whole raw (10)
        (10,  1,  614.0), (10,  2, 147.0),
        (10,100,   12.5), (10,200,  10.5), (10,300,  0.5),
        (10,400,    0.0), (10,500,   0.5), (10,600,  0.3),
        (10,700,    3.0), (10,800,   4.2), (10,900,  1.5),
    ]
    # fmt: on
    conn.executemany(
        "INSERT INTO food_nutrients (food_id, nutrient_id, value) VALUES (?,?,?)",
        food_nutrients,
    )
    conn.commit()


def _export_foods(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT f.id, f.name, f.name_en, fg.name AS food_group
        FROM   foods f
        LEFT JOIN food_groups fg ON fg.id = f.food_group_id
        ORDER BY f.id
        """
    ).fetchall()

    result = []
    for r in rows:
        nutrients_raw = calculate_food_nutrition(conn, r["id"], amount_g=100)
        result.append(
            {
                "id": r["id"],
                "name": r["name"],
                "name_en": r["name_en"],
                "food_group": r["food_group"],
                "nutrients_per_100g": [
                    {
                        "name": nv.name,
                        "name_en": nv.name_en,
                        "value": round(nv.value_total, 3),
                        "unit": nv.unit,
                    }
                    for nv in nutrients_raw
                ],
            }
        )
    return result


def _export_recipes(conn: sqlite3.Connection) -> list[dict]:
    # Create a couple of demo recipes
    demo_recipes = [
        {
            "name": "Pasta Bolognese",
            "servings": 4,
            "description": "Classic Italian meat sauce with pasta",
            "ingredients": [
                (4, 400, "minced"),        # 400 g beef
                (2, 320, None),            # 320 g pasta
                (3, 200, None),            # 200 g tomato purée
                (5, 150, "finely chopped"),# 150 g onion
            ],
        },
        {
            "name": "Laks med ris og broccoli",
            "servings": 2,
            "description": "Simple salmon with rice and broccoli",
            "ingredients": [
                (7, 300, None),   # 300 g salmon
                (8, 160, None),   # 160 g rice
                (9, 200, None),   # 200 g broccoli
            ],
        },
        {
            "name": "Omelet med grøntsager",
            "servings": 1,
            "description": "Quick vegetable omelette",
            "ingredients": [
                (10, 150, None),  # 150 g eggs ≈ 3 eggs
                (9,   80, None),  # 80 g broccoli
                (5,   50, None),  # 50 g onion
            ],
        },
    ]

    result = []
    for demo in demo_recipes:
        rid = create_recipe(conn, demo["name"],
                            servings=demo["servings"],
                            description=demo["description"])
        for food_id, amount_g, note in demo["ingredients"]:
            add_ingredient(conn, rid, food_id=food_id, amount_g=amount_g, note=note)

        nutrition = calculate_recipe_nutrition(conn, rid)
        ings = list_ingredients(conn, rid)

        result.append(
            {
                "id": rid,
                "name": demo["name"],
                "servings": demo["servings"],
                "description": demo["description"],
                "total_weight_g": nutrition.total_weight_g,
                "weight_per_serving_g": nutrition.weight_per_serving_g,
                "ingredients": [
                    {
                        "food_id": i["food_id"],
                        "food_name": i["food_name"],
                        "food_name_en": i["food_name_en"] or "",
                        "amount_g": i["amount_g"],
                        "note": i["note"] or "",
                    }
                    for i in ings
                ],
                "nutrition_per_serving": [
                    {
                        "name": nv.name,
                        "name_en": nv.name_en,
                        "value_per_serving": round(nv.value_per_serving, 3),
                        "unit": nv.unit,
                    }
                    for nv in nutrition.nutrients
                ],
            }
        )
    return result


def main() -> None:
    out_dir = Path(__file__).parent.parent / "docs" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = _make_conn()
    _seed(conn)

    foods = _export_foods(conn)
    recipes = _export_recipes(conn)

    payload = {
        "meta": {
            "source": "Sample data for Foodess demo — "
                      "frida.fooddata.dk, National Food Institute, DTU",
            "note": "Values are approximate and for demonstration purposes only.",
        },
        "foods": foods,
        "recipes": recipes,
    }

    out_path = out_dir / "foods.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    print(f"Exported {len(foods)} foods and {len(recipes)} recipes → {out_path}")


if __name__ == "__main__":
    main()
