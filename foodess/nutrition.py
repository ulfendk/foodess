"""
Nutritional calculation engine.

All Frida values are stored per 100 g edible part.
This module scales those values by the actual ingredient weights
and aggregates them across all recipe ingredients.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field


@dataclass
class NutrientValue:
    nutrient_id: int
    name: str
    name_en: str | None
    unit: str
    value_total: float        # across entire recipe
    value_per_serving: float  # per portion


@dataclass
class NutritionResult:
    recipe_id: int
    recipe_name: str
    servings: float
    total_weight_g: float
    weight_per_serving_g: float
    nutrients: list[NutrientValue] = field(default_factory=list)

    def get(self, nutrient_name: str) -> NutrientValue | None:
        """Look up a nutrient by (partial) name, case-insensitive."""
        nl = nutrient_name.lower()
        for nv in self.nutrients:
            if nl in nv.name.lower() or (nv.name_en and nl in nv.name_en.lower()):
                return nv
        return None

    def summary(self) -> dict[str, float | None]:
        """Return a dict of key macro values per serving."""
        keys = {
            "energy_kj":    ("energi, kj", "energy, kj", "energi"),
            "energy_kcal":  ("energi, kcal", "energy, kcal", "kcal"),
            "protein_g":    ("protein",),
            "fat_g":        ("fedt", "fat"),
            "carbohydrate_g": ("kulhydrat", "carbohydrate"),
            "dietary_fibre_g": ("kostfibre", "dietary fibre", "fiber"),
            "sugar_g":      ("sukker", "sugar"),
            "salt_g":       ("salt",),
        }
        result: dict[str, float | None] = {}
        for key, names in keys.items():
            for n in names:
                nv = self.get(n)
                if nv is not None:
                    result[key] = round(nv.value_per_serving, 2)
                    break
            else:
                result[key] = None
        return result


def calculate_recipe_nutrition(
    conn: sqlite3.Connection,
    recipe_id: int,
) -> NutritionResult:
    """
    Calculate nutritional values for every portion of a recipe.

    Each nutrient value is scaled by ingredient weight and divided by
    the number of servings.
    """
    recipe = conn.execute(
        "SELECT id, name, servings FROM recipes WHERE id=?", (recipe_id,)
    ).fetchone()
    if recipe is None:
        raise ValueError(f"Recipe {recipe_id} not found")

    servings = float(recipe["servings"])

    # Fetch all ingredients with their amounts
    ingredients = conn.execute(
        "SELECT food_id, amount_g FROM recipe_ingredients WHERE recipe_id=?",
        (recipe_id,),
    ).fetchall()

    if not ingredients:
        return NutritionResult(
            recipe_id=recipe_id,
            recipe_name=recipe["name"],
            servings=servings,
            total_weight_g=0.0,
            weight_per_serving_g=0.0,
        )

    total_weight_g = sum(row["amount_g"] for row in ingredients)

    # Accumulate nutrient values: nutrient_id -> scaled sum (for whole recipe)
    nutrient_totals: dict[int, float] = {}
    food_ids = [row["food_id"] for row in ingredients]

    for ing in ingredients:
        food_id = ing["food_id"]
        amount_g = ing["amount_g"]
        scale = amount_g / 100.0  # Frida values are per 100 g

        rows = conn.execute(
            """SELECT nutrient_id, value
               FROM food_nutrients
               WHERE food_id=? AND value IS NOT NULL""",
            (food_id,),
        ).fetchall()

        for row in rows:
            nid = row["nutrient_id"]
            nutrient_totals[nid] = nutrient_totals.get(nid, 0.0) + row["value"] * scale

    # Fetch nutrient metadata for the nutrients we have values for
    if not nutrient_totals:
        return NutritionResult(
            recipe_id=recipe_id,
            recipe_name=recipe["name"],
            servings=servings,
            total_weight_g=total_weight_g,
            weight_per_serving_g=total_weight_g / servings,
        )

    placeholders = ",".join("?" * len(nutrient_totals))
    nutrient_meta = conn.execute(
        f"""SELECT id, name, name_en, unit, sort_order
            FROM nutrients WHERE id IN ({placeholders})
            ORDER BY sort_order, name""",
        list(nutrient_totals.keys()),
    ).fetchall()

    nutrient_values = []
    for meta in nutrient_meta:
        total = nutrient_totals[meta["id"]]
        nutrient_values.append(
            NutrientValue(
                nutrient_id=meta["id"],
                name=meta["name"],
                name_en=meta["name_en"],
                unit=meta["unit"],
                value_total=round(total, 4),
                value_per_serving=round(total / servings, 4),
            )
        )

    return NutritionResult(
        recipe_id=recipe_id,
        recipe_name=recipe["name"],
        servings=servings,
        total_weight_g=total_weight_g,
        weight_per_serving_g=total_weight_g / servings,
        nutrients=nutrient_values,
    )


def calculate_food_nutrition(
    conn: sqlite3.Connection,
    food_id: int,
    amount_g: float,
) -> list[NutrientValue]:
    """
    Calculate nutrient values for a given amount of a single food.
    Returns a list sorted by sort_order.
    """
    scale = amount_g / 100.0
    rows = conn.execute(
        """SELECT n.id, n.name, n.name_en, n.unit, fn.value, n.sort_order
           FROM food_nutrients fn
           JOIN nutrients n ON fn.nutrient_id = n.id
           WHERE fn.food_id = ? AND fn.value IS NOT NULL
           ORDER BY n.sort_order, n.name""",
        (food_id,),
    ).fetchall()

    return [
        NutrientValue(
            nutrient_id=row["id"],
            name=row["name"],
            name_en=row["name_en"],
            unit=row["unit"],
            value_total=round(row["value"] * scale, 4),
            value_per_serving=round(row["value"] * scale, 4),
        )
        for row in rows
    ]
