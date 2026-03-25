"""Tests for recipe CRUD operations."""

import pytest
from foodess.recipes import (
    create_recipe, update_recipe, delete_recipe,
    get_recipe, list_recipes,
    add_ingredient, update_ingredient, remove_ingredient, list_ingredients,
)


def test_create_and_get_recipe(conn):
    rid = create_recipe(conn, "Pasta", servings=4, description="Simple pasta")
    r = get_recipe(conn, rid)
    assert r["name"] == "Pasta"
    assert r["servings"] == 4.0
    assert r["description"] == "Simple pasta"


def test_create_recipe_invalid_servings(conn):
    with pytest.raises(ValueError):
        create_recipe(conn, "Bad recipe", servings=0)
    with pytest.raises(ValueError):
        create_recipe(conn, "Bad recipe", servings=-1)


def test_list_recipes(conn):
    create_recipe(conn, "Recipe A")
    create_recipe(conn, "Recipe B")
    recipes = list_recipes(conn)
    names = [r["name"] for r in recipes]
    assert "Recipe A" in names
    assert "Recipe B" in names


def test_update_recipe(conn):
    rid = create_recipe(conn, "Old name", servings=2)
    update_recipe(conn, rid, name="New name", servings=6)
    r = get_recipe(conn, rid)
    assert r["name"] == "New name"
    assert r["servings"] == 6.0


def test_delete_recipe(conn):
    rid = create_recipe(conn, "To delete")
    delete_recipe(conn, rid)
    assert get_recipe(conn, rid) is None


def test_delete_recipe_cascades_ingredients(conn):
    rid = create_recipe(conn, "With ingredients", servings=2)
    add_ingredient(conn, rid, food_id=1, amount_g=200)
    delete_recipe(conn, rid)
    # Ingredients should be gone too
    rows = conn.execute(
        "SELECT * FROM recipe_ingredients WHERE recipe_id=?", (rid,)
    ).fetchall()
    assert rows == []


def test_add_ingredient(conn):
    rid = create_recipe(conn, "My recipe")
    iid = add_ingredient(conn, rid, food_id=1, amount_g=300, note="sliced")
    ings = list_ingredients(conn, rid)
    assert len(ings) == 1
    assert ings[0]["amount_g"] == 300
    assert ings[0]["note"] == "sliced"
    assert ings[0]["food_id"] == 1


def test_add_ingredient_invalid_amount(conn):
    rid = create_recipe(conn, "Test")
    with pytest.raises(ValueError):
        add_ingredient(conn, rid, food_id=1, amount_g=0)


def test_add_ingredient_unknown_food(conn):
    rid = create_recipe(conn, "Test")
    with pytest.raises(ValueError):
        add_ingredient(conn, rid, food_id=9999, amount_g=100)


def test_update_ingredient(conn):
    rid = create_recipe(conn, "Test")
    iid = add_ingredient(conn, rid, food_id=1, amount_g=100)
    update_ingredient(conn, iid, amount_g=250, note="diced")
    ings = list_ingredients(conn, rid)
    assert ings[0]["amount_g"] == 250
    assert ings[0]["note"] == "diced"


def test_remove_ingredient(conn):
    rid = create_recipe(conn, "Test")
    iid = add_ingredient(conn, rid, food_id=1, amount_g=100)
    remove_ingredient(conn, iid)
    assert list_ingredients(conn, rid) == []
