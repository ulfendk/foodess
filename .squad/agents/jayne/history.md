# Project Context

- **Owner:** Regin Nielsen
- **Project:** foodess — web-based recipe database with detailed nutritional data from frida.fooddata.dk
- **Stack:** .NET 10 / C#, ASP.NET Core, Entity Framework Core, Blazor (or Razor Pages), SQL database
- **Created:** 2026-03-25T13:49:55Z

## Learnings

<!-- Append new learnings below. Each entry is something lasting about the project. -->

### 2026-03-25 — Python test suite review + test strategy draft

Read all four Python test files (`test_db.py`, `test_frida_importer.py`, `test_nutrition.py`, `test_recipes.py`).

**What the Python suite covers well:**
- Schema creation (7 tables) and idempotency of `init_db`
- FRIDA Excel import: counts, replace/idempotency, log table, FileNotFoundError
- Nutrition calculation: 100 g base, linear scaling, multi-ingredient aggregation, fractional servings
- Empty recipe (0 weight, no nutrients), unknown recipe ID (`ValueError`)
- `nutrition.summary()` dict with energy_kcal and protein_g
- Recipe CRUD: create/update/delete, cascade delete of ingredients
- Ingredient validation: 0 amount rejected, unknown food_id rejected

**Gaps identified (not covered by Python tests — must add in .NET):**
- `null` nutrient value in FRIDA row (NullRef risk in calculator)
- Explicit zero nutrient value (must not be filtered as missing)
- Nutrient unit field preservation (kJ vs kcal)
- Nutrient present for some foods but not others in an aggregated recipe
- API HTTP contract (status codes, response shape — Python tests are all at service level)
- Malformed/corrupt Excel file handling (non-Excel bytes)
- Missing Parameter or FoodGroup sheet in FRIDA workbook

**Key constants from the test fixture:**
- Food 1: Chicken breast, raw — Protein 31 g, Fat 3.6 g, Energy 165 kcal per 100 g
- Food 2: Pasta, dry — Protein 13 g, Carbohydrate 75 g per 100 g
- Food 3: Tomato purée — Protein 1.7 g, Fat 0.4 g, Carbohydrate 8 g per 100 g
- Nutrients: Protein (100), Fedt/Fat (200), Kulhydrat/Carbohydrate (300)

**Drafted:** `docs/test-strategy.md` and `.squad/decisions/inbox/jayne-test-strategy.md`
