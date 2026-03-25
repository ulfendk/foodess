# Foodess

A recipe database that calculates nutritional values per portion, powered by the
[DTU Frida food composition database](https://frida.fooddata.dk).

## Features

- Import the official DTU Frida food dataset (Excel format)
- Search 1 000+ Danish foods by name (Danish or English)
- Build recipes from Frida food items with gram-precise amounts
- Calculate complete nutritional breakdown per serving (all Frida parameters)
- Macro summary (energy, protein, fat, carbs, fibre, salt) per portion
- Persistent SQLite database; fully scriptable CLI

## Installation

```bash
pip install -e .
```

Python 3.11+ required.

## Getting the Frida dataset

1. Go to <https://frida.fooddata.dk/data?lang=en>
2. Fill in the form; a download link will be sent to your email
3. Download the `.xlsx` file

> **Attribution required:** Food data (frida.fooddata.dk), version 5.5, 2025,
> National Food Institute, Technical University of Denmark.

## Quick start

```bash
# 1. Import the Frida dataset (one-time setup)
foodess import-frida frida_5.5.xlsx --version 5.5

# 2. Search for ingredients
foodess food search chicken
foodess food search pasta

# 3. View nutrients for 150 g of food ID 876
foodess food show 876 --amount 150

# 4. Create a recipe
foodess recipe add "Pasta Bolognese" --servings 4 --description "Classic Italian"

# 5. Add ingredients (use food IDs from step 2)
foodess recipe ingredient add 1 --food <chicken_id> --amount 400
foodess recipe ingredient add 1 --food <pasta_id>   --amount 320
foodess recipe ingredient add 1 --food <tomato_id>  --amount 200

# 6. Calculate nutrition per serving
foodess recipe nutrition 1          # macro summary
foodess recipe nutrition 1 --full   # all Frida parameters

# 7. List recipes
foodess recipe list

# 8. Show recipe with ingredients
foodess recipe show 1
```

## CLI reference

```
foodess [--db PATH] COMMAND

Commands:
  import-frida XLSX_FILE     Import Frida Excel dataset
  food search QUERY          Search food items
  food show FOOD_ID          Show nutrients for a food item
  recipe add NAME            Create a new recipe
  recipe list                List all recipes
  recipe show RECIPE_ID      Show recipe and ingredients
  recipe update RECIPE_ID    Update name / servings / description
  recipe delete RECIPE_ID    Delete a recipe
  recipe ingredient add      Add an ingredient to a recipe
  recipe ingredient update   Update ingredient amount / note
  recipe ingredient remove   Remove an ingredient
  recipe nutrition RECIPE_ID Calculate nutrition per serving
```

The database path defaults to `~/.foodess/foodess.db`.
Override with `--db PATH` or the `FOODESS_DB` environment variable.

## Running tests

```bash
pip install pytest
pytest
```

## Data source

Nutritional data: **Food data (frida.fooddata.dk)**, National Food Institute,
Technical University of Denmark.
All values are per 100 g edible part as published by DTU.
