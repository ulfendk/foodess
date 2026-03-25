"""Recipe CRUD operations."""

from __future__ import annotations

import sqlite3


# ---------------------------------------------------------------------------
# Recipes
# ---------------------------------------------------------------------------

def create_recipe(
    conn: sqlite3.Connection,
    name: str,
    servings: float = 1,
    description: str | None = None,
) -> int:
    """Insert a new recipe and return its ID."""
    if servings <= 0:
        raise ValueError("servings must be > 0")
    cur = conn.execute(
        "INSERT INTO recipes (name, description, servings) VALUES (?, ?, ?)",
        (name.strip(), description, servings),
    )
    conn.commit()
    return cur.lastrowid


def update_recipe(
    conn: sqlite3.Connection,
    recipe_id: int,
    *,
    name: str | None = None,
    servings: float | None = None,
    description: str | None = None,
) -> None:
    """Update recipe fields."""
    recipe = get_recipe(conn, recipe_id)
    if recipe is None:
        raise ValueError(f"Recipe {recipe_id} not found")

    new_name = name.strip() if name is not None else recipe["name"]
    new_servings = servings if servings is not None else recipe["servings"]
    new_desc = description if description is not None else recipe["description"]

    if new_servings <= 0:
        raise ValueError("servings must be > 0")

    conn.execute(
        "UPDATE recipes SET name=?, description=?, servings=? WHERE id=?",
        (new_name, new_desc, new_servings, recipe_id),
    )
    conn.commit()


def delete_recipe(conn: sqlite3.Connection, recipe_id: int) -> None:
    """Delete a recipe and all its ingredients (cascaded)."""
    conn.execute("DELETE FROM recipes WHERE id=?", (recipe_id,))
    conn.commit()


def get_recipe(conn: sqlite3.Connection, recipe_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM recipes WHERE id=?", (recipe_id,)
    ).fetchone()


def list_recipes(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM recipes ORDER BY name"
    ).fetchall()


# ---------------------------------------------------------------------------
# Ingredients
# ---------------------------------------------------------------------------

def add_ingredient(
    conn: sqlite3.Connection,
    recipe_id: int,
    food_id: int,
    amount_g: float,
    note: str | None = None,
) -> int:
    """Add an ingredient to a recipe. Returns the ingredient row ID."""
    if amount_g <= 0:
        raise ValueError("amount_g must be > 0")

    # Verify the recipe and food exist
    if conn.execute("SELECT 1 FROM recipes WHERE id=?", (recipe_id,)).fetchone() is None:
        raise ValueError(f"Recipe {recipe_id} not found")
    if conn.execute("SELECT 1 FROM foods WHERE id=?", (food_id,)).fetchone() is None:
        raise ValueError(f"Food {food_id} not found in database")

    cur = conn.execute(
        "INSERT INTO recipe_ingredients (recipe_id, food_id, amount_g, note) VALUES (?, ?, ?, ?)",
        (recipe_id, food_id, amount_g, note),
    )
    conn.commit()
    return cur.lastrowid


def update_ingredient(
    conn: sqlite3.Connection,
    ingredient_id: int,
    *,
    amount_g: float | None = None,
    note: str | None = None,
) -> None:
    row = conn.execute(
        "SELECT * FROM recipe_ingredients WHERE id=?", (ingredient_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Ingredient {ingredient_id} not found")

    new_amount = amount_g if amount_g is not None else row["amount_g"]
    new_note = note if note is not None else row["note"]

    if new_amount <= 0:
        raise ValueError("amount_g must be > 0")

    conn.execute(
        "UPDATE recipe_ingredients SET amount_g=?, note=? WHERE id=?",
        (new_amount, new_note, ingredient_id),
    )
    conn.commit()


def remove_ingredient(conn: sqlite3.Connection, ingredient_id: int) -> None:
    conn.execute("DELETE FROM recipe_ingredients WHERE id=?", (ingredient_id,))
    conn.commit()


def list_ingredients(conn: sqlite3.Connection, recipe_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT ri.id, ri.amount_g, ri.note,
                  f.id AS food_id, f.name AS food_name, f.name_en AS food_name_en,
                  fg.name AS food_group
           FROM recipe_ingredients ri
           JOIN foods f ON ri.food_id = f.id
           LEFT JOIN food_groups fg ON f.food_group_id = fg.id
           WHERE ri.recipe_id = ?
           ORDER BY ri.id""",
        (recipe_id,),
    ).fetchall()
