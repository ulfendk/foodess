"""Tests for the nutrition calculation engine."""

import pytest
from foodess.recipes import create_recipe, add_ingredient
from foodess.nutrition import calculate_recipe_nutrition, calculate_food_nutrition


def test_calculate_food_nutrition_100g(conn):
    """100 g of chicken breast should return the exact Frida values."""
    nutrients = calculate_food_nutrition(conn, food_id=1, amount_g=100)
    by_name = {nv.name: nv for nv in nutrients}
    assert abs(by_name["Protein"].value_total - 31.0) < 0.01
    assert abs(by_name["Fedt"].value_total - 3.6) < 0.01
    assert abs(by_name["Energi, kcal"].value_total - 165.0) < 0.1


def test_calculate_food_nutrition_scaled(conn):
    """200 g should double the values."""
    n100 = {nv.nutrient_id: nv.value_total for nv in calculate_food_nutrition(conn, 1, 100)}
    n200 = {nv.nutrient_id: nv.value_total for nv in calculate_food_nutrition(conn, 1, 200)}
    for nid in n100:
        assert abs(n200[nid] - 2 * n100[nid]) < 0.001


def test_recipe_nutrition_single_ingredient(conn):
    rid = create_recipe(conn, "Chicken only", servings=1)
    add_ingredient(conn, rid, food_id=1, amount_g=200)  # 200 g chicken

    result = calculate_recipe_nutrition(conn, rid)
    assert result.servings == 1
    assert result.total_weight_g == 200.0
    assert result.weight_per_serving_g == 200.0

    by_name = {nv.name: nv for nv in result.nutrients}
    # 200 g = 2× the per-100g values; 1 serving → same as total
    assert abs(by_name["Protein"].value_per_serving - 62.0) < 0.01
    assert abs(by_name["Fedt"].value_per_serving - 7.2) < 0.01


def test_recipe_nutrition_multiple_ingredients(conn):
    rid = create_recipe(conn, "Pasta dish", servings=2)
    add_ingredient(conn, rid, food_id=1, amount_g=300)   # 300 g chicken
    add_ingredient(conn, rid, food_id=2, amount_g=200)   # 200 g pasta
    add_ingredient(conn, rid, food_id=3, amount_g=100)   # 100 g tomato purée

    result = calculate_recipe_nutrition(conn, rid)
    assert result.total_weight_g == 600.0
    assert result.weight_per_serving_g == 300.0

    by_name = {nv.name: nv for nv in result.nutrients}

    # Expected protein per serving (1 of 2):
    #   chicken: 300/100 * 31   = 93  g protein total
    #   pasta:   200/100 * 13   = 26  g protein total
    #   tomato:  100/100 * 1.7  = 1.7 g protein total
    #   total: 120.7 / 2 servings = 60.35 g
    expected_protein = (300 / 100 * 31 + 200 / 100 * 13 + 100 / 100 * 1.7) / 2
    assert abs(by_name["Protein"].value_per_serving - expected_protein) < 0.01


def test_recipe_nutrition_empty_recipe(conn):
    rid = create_recipe(conn, "Empty")
    result = calculate_recipe_nutrition(conn, rid)
    assert result.total_weight_g == 0.0
    assert result.nutrients == []


def test_recipe_nutrition_unknown_recipe(conn):
    with pytest.raises(ValueError):
        calculate_recipe_nutrition(conn, recipe_id=9999)


def test_nutrition_summary(conn):
    rid = create_recipe(conn, "Summary test", servings=1)
    add_ingredient(conn, rid, food_id=1, amount_g=100)
    result = calculate_recipe_nutrition(conn, rid)
    s = result.summary()
    # We have kcal data in our test fixture
    assert s["energy_kcal"] == 165.0
    assert s["protein_g"] == 31.0


def test_recipe_nutrition_fractional_servings(conn):
    rid = create_recipe(conn, "Fractional", servings=2.5)
    add_ingredient(conn, rid, food_id=2, amount_g=250)  # 250 g pasta
    result = calculate_recipe_nutrition(conn, rid)
    by_name = {nv.name: nv for nv in result.nutrients}
    # Total carbs: 250/100 * 75 = 187.5 g / 2.5 servings = 75 g per serving
    assert abs(by_name["Kulhydrat"].value_per_serving - 75.0) < 0.01
