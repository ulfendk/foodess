"""
Foodess CLI – recipe database with nutritional calculation.

Usage examples:

    # Import Frida dataset
    foodess import-frida frida_5.5.xlsx --version 5.5

    # Search for ingredients
    foodess food search chicken

    # Show nutrients for a food (100 g)
    foodess food show 876

    # Manage recipes
    foodess recipe add "Spaghetti Bolognese" --servings 4
    foodess recipe list
    foodess recipe ingredient add 1 --food 876 --amount 500
    foodess recipe nutrition 1
"""

from __future__ import annotations

import sys
from pathlib import Path

import click
from tabulate import tabulate

from foodess.db import get_connection, init_db
from foodess.frida import import_frida_excel, search_foods, get_food_nutrients
from foodess.recipes import (
    create_recipe, update_recipe, delete_recipe,
    get_recipe, list_recipes,
    add_ingredient, update_ingredient, remove_ingredient, list_ingredients,
)
from foodess.nutrition import calculate_recipe_nutrition, calculate_food_nutrition


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _get_conn(db_path: str | None):
    from pathlib import Path
    path = Path(db_path) if db_path else None
    conn = get_connection(path)
    init_db(conn)
    return conn


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------

@click.group()
@click.option("--db", "db_path", envvar="FOODESS_DB", default=None,
              help="Path to SQLite database (default: ~/.foodess/foodess.db)")
@click.pass_context
def main(ctx, db_path):
    """Foodess – recipe database with DTU Frida nutritional data."""
    ctx.ensure_object(dict)
    ctx.obj["db_path"] = db_path


# ---------------------------------------------------------------------------
# import-frida
# ---------------------------------------------------------------------------

@main.command("import-frida")
@click.argument("xlsx_file", type=click.Path(exists=True))
@click.option("--version", default="unknown", show_default=True,
              help="Frida dataset version string, e.g. '5.5'")
@click.option("--replace", is_flag=True, default=False,
              help="Delete all existing Frida data before import")
@click.pass_context
def import_frida(ctx, xlsx_file, version, replace):
    """Import the DTU Frida food data Excel spreadsheet.

    \b
    Download the spreadsheet at https://frida.fooddata.dk/data
    (free, requires email registration).

    \b
    Credit: Food data (frida.fooddata.dk), National Food Institute, DTU.
    """
    conn = _get_conn(ctx.obj["db_path"])
    click.echo(f"Importing {xlsx_file} …")
    try:
        counts = import_frida_excel(conn, xlsx_file, frida_version=version, replace=replace)
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    click.echo(
        f"Imported: {counts['foods']} foods, {counts['nutrients']} nutrients, "
        f"{counts['values']} values  ({counts['groups']} food groups)"
    )
    click.echo(
        "\nData source: Food data (frida.fooddata.dk), "
        f"version {version}, National Food Institute, Technical University of Denmark."
    )


# ---------------------------------------------------------------------------
# food subgroup
# ---------------------------------------------------------------------------

@main.group()
def food():
    """Search and inspect food items from the Frida database."""


@food.command("search")
@click.argument("query")
@click.option("--limit", default=20, show_default=True)
@click.pass_context
def food_search(ctx, query, limit):
    """Search for food items by name (Danish or English)."""
    conn = _get_conn(ctx.obj["db_path"])
    results = search_foods(conn, query, limit=limit)
    if not results:
        click.echo("No foods found.")
        return
    rows = [(r["id"], r["name"], r["name_en"] or "", r["food_group"] or "") for r in results]
    click.echo(tabulate(rows, headers=["ID", "Name (DA)", "Name (EN)", "Group"]))


@food.command("show")
@click.argument("food_id", type=int)
@click.option("--amount", default=100.0, show_default=True,
              help="Amount in grams to calculate for (default 100 g = per-100g values).")
@click.pass_context
def food_show(ctx, food_id, amount):
    """Show nutritional values for a food item."""
    conn = _get_conn(ctx.obj["db_path"])
    row = conn.execute(
        "SELECT id, name, name_en FROM foods WHERE id=?", (food_id,)
    ).fetchone()
    if row is None:
        click.echo(f"Food ID {food_id} not found.", err=True)
        sys.exit(1)

    click.echo(f"\n{row['name']}" + (f" / {row['name_en']}" if row["name_en"] else ""))
    click.echo(f"Frida food ID: {food_id}  |  Amount: {amount} g\n")

    nutrients = calculate_food_nutrition(conn, food_id, amount)
    if not nutrients:
        click.echo("No nutritional data available.")
        return

    rows = [(nv.name, nv.name_en or "", f"{nv.value_total:.2f}", nv.unit) for nv in nutrients]
    click.echo(tabulate(rows, headers=["Nutrient (DA)", "Nutrient (EN)", "Value", "Unit"]))
    click.echo(
        "\nSource: Food data (frida.fooddata.dk), National Food Institute, DTU."
    )


# ---------------------------------------------------------------------------
# recipe subgroup
# ---------------------------------------------------------------------------

@main.group()
def recipe():
    """Manage recipes."""


@recipe.command("add")
@click.argument("name")
@click.option("--servings", default=1.0, show_default=True, type=float)
@click.option("--description", default=None)
@click.pass_context
def recipe_add(ctx, name, servings, description):
    """Create a new recipe."""
    conn = _get_conn(ctx.obj["db_path"])
    rid = create_recipe(conn, name, servings=servings, description=description)
    click.echo(f"Created recipe #{rid}: {name}  ({servings} serving(s))")


@recipe.command("list")
@click.pass_context
def recipe_list(ctx):
    """List all recipes."""
    conn = _get_conn(ctx.obj["db_path"])
    recipes = list_recipes(conn)
    if not recipes:
        click.echo("No recipes yet. Use 'foodess recipe add' to create one.")
        return
    rows = [(r["id"], r["name"], r["servings"], r["description"] or "") for r in recipes]
    click.echo(tabulate(rows, headers=["ID", "Name", "Servings", "Description"]))


@recipe.command("show")
@click.argument("recipe_id", type=int)
@click.pass_context
def recipe_show(ctx, recipe_id):
    """Show a recipe and its ingredients."""
    conn = _get_conn(ctx.obj["db_path"])
    r = get_recipe(conn, recipe_id)
    if r is None:
        click.echo(f"Recipe {recipe_id} not found.", err=True)
        sys.exit(1)

    click.echo(f"\n{r['name']}  (ID: {r['id']}, {r['servings']} serving(s))")
    if r["description"]:
        click.echo(r["description"])
    click.echo()

    ings = list_ingredients(conn, recipe_id)
    if not ings:
        click.echo("No ingredients yet. Use 'foodess recipe ingredient add'.")
        return

    rows = [
        (ing["id"], ing["food_id"], ing["food_name"], f"{ing['amount_g']} g", ing["note"] or "")
        for ing in ings
    ]
    click.echo(tabulate(rows, headers=["Ing#", "Food ID", "Food", "Amount", "Note"]))
    click.echo(f"\nTotal weight: {sum(i['amount_g'] for i in ings):.0f} g")


@recipe.command("update")
@click.argument("recipe_id", type=int)
@click.option("--name", default=None)
@click.option("--servings", default=None, type=float)
@click.option("--description", default=None)
@click.pass_context
def recipe_update(ctx, recipe_id, name, servings, description):
    """Update recipe metadata."""
    conn = _get_conn(ctx.obj["db_path"])
    try:
        update_recipe(conn, recipe_id, name=name, servings=servings, description=description)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    click.echo(f"Recipe #{recipe_id} updated.")


@recipe.command("delete")
@click.argument("recipe_id", type=int)
@click.confirmation_option(prompt="Delete this recipe and all its ingredients?")
@click.pass_context
def recipe_delete(ctx, recipe_id):
    """Delete a recipe."""
    conn = _get_conn(ctx.obj["db_path"])
    delete_recipe(conn, recipe_id)
    click.echo(f"Recipe #{recipe_id} deleted.")


# ---------------------------------------------------------------------------
# recipe ingredient subgroup
# ---------------------------------------------------------------------------

@recipe.group()
def ingredient():
    """Manage ingredients in a recipe."""


@ingredient.command("add")
@click.argument("recipe_id", type=int)
@click.option("--food", "food_id", required=True, type=int,
              help="Frida food ID (use 'foodess food search' to find)")
@click.option("--amount", "amount_g", required=True, type=float,
              help="Amount in grams")
@click.option("--note", default=None, help="Optional note, e.g. 'finely chopped'")
@click.pass_context
def ingredient_add(ctx, recipe_id, food_id, amount_g, note):
    """Add an ingredient to a recipe."""
    conn = _get_conn(ctx.obj["db_path"])
    try:
        iid = add_ingredient(conn, recipe_id, food_id, amount_g, note=note)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    food = conn.execute("SELECT name FROM foods WHERE id=?", (food_id,)).fetchone()
    fname = food["name"] if food else f"food #{food_id}"
    click.echo(f"Added {amount_g} g of {fname} to recipe #{recipe_id}  (ingredient #{iid})")


@ingredient.command("update")
@click.argument("ingredient_id", type=int)
@click.option("--amount", "amount_g", default=None, type=float)
@click.option("--note", default=None)
@click.pass_context
def ingredient_update(ctx, ingredient_id, amount_g, note):
    """Update an ingredient's amount or note."""
    conn = _get_conn(ctx.obj["db_path"])
    try:
        update_ingredient(conn, ingredient_id, amount_g=amount_g, note=note)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    click.echo(f"Ingredient #{ingredient_id} updated.")


@ingredient.command("remove")
@click.argument("ingredient_id", type=int)
@click.pass_context
def ingredient_remove(ctx, ingredient_id):
    """Remove an ingredient from a recipe."""
    conn = _get_conn(ctx.obj["db_path"])
    remove_ingredient(conn, ingredient_id)
    click.echo(f"Ingredient #{ingredient_id} removed.")


# ---------------------------------------------------------------------------
# recipe nutrition
# ---------------------------------------------------------------------------

@recipe.command("nutrition")
@click.argument("recipe_id", type=int)
@click.option("--full", is_flag=True, default=False,
              help="Show all nutrients, not just key macros.")
@click.pass_context
def recipe_nutrition(ctx, recipe_id, full):
    """Calculate and display nutritional values per serving."""
    conn = _get_conn(ctx.obj["db_path"])
    try:
        result = calculate_recipe_nutrition(conn, recipe_id)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    click.echo(f"\n{result.recipe_name}  –  nutritional values per serving")
    click.echo(f"Servings: {result.servings}  |  Total weight: {result.total_weight_g:.0f} g"
               f"  |  Per serving: {result.weight_per_serving_g:.0f} g\n")

    if not result.nutrients:
        click.echo("No nutritional data available (have you imported the Frida dataset?)")
        return

    if full:
        rows = [
            (nv.name, nv.name_en or "", f"{nv.value_per_serving:.2f}", nv.unit)
            for nv in result.nutrients
        ]
        click.echo(tabulate(rows, headers=["Nutrient (DA)", "Nutrient (EN)", "Per serving", "Unit"]))
    else:
        summary = result.summary()
        rows = [
            ("Energy", f"{summary.get('energy_kj', '-')}", "kJ"),
            ("Energy", f"{summary.get('energy_kcal', '-')}", "kcal"),
            ("Protein", f"{summary.get('protein_g', '-')}", "g"),
            ("Fat", f"{summary.get('fat_g', '-')}", "g"),
            ("Carbohydrates", f"{summary.get('carbohydrate_g', '-')}", "g"),
            ("  of which sugars", f"{summary.get('sugar_g', '-')}", "g"),
            ("Dietary fibre", f"{summary.get('dietary_fibre_g', '-')}", "g"),
            ("Salt", f"{summary.get('salt_g', '-')}", "g"),
        ]
        click.echo(tabulate(rows, headers=["Nutrient", "Per serving", "Unit"]))
        click.echo("\nUse --full to see all nutrients.")

    click.echo(
        "\nSource: Food data (frida.fooddata.dk), National Food Institute, DTU."
    )
