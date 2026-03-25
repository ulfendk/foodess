# Test Strategy — Foodess (.NET 10 / C#)

> Authored by: Jayne (QA)
> Status: Draft — paths are placeholders pending Mal's solution scaffold

---

## 1. Overview

Foodess is a recipe database backed by FRIDA nutritional data. The test strategy must cover:

- Correctness of nutritional calculations (scaling, per-serving math, aggregation)
- Integrity of FRIDA data import (valid, malformed, missing, zero-value records)
- API contract validation (request/response shape, error codes)
- Database layer (schema integrity, cascade behaviour, idempotency)

All new test code will be written in **C# with xUnit** as the default framework.

---

## 2. Test Layers

### 2.1 Unit Tests — Core / Services

**Scope:** Pure business logic with no I/O.

| What to test | Notes |
|---|---|
| `NutritionCalculator` — scale nutrients by ingredient weight | Test 100 g base, 0 g, 0.5 g, 999 g |
| `NutritionCalculator` — aggregate multiple ingredients | Protein/fat/carb totals across 3+ foods |
| `NutritionCalculator` — per-serving division | Including fractional servings (e.g. 2.5) |
| `NutritionSummary` — energy/protein/carb extraction | Null nutrient values must return 0, not throw |
| `RecipeService` — validation: servings must be > 0 | 0 and negative values must throw `ArgumentException` |
| `RecipeService` — validation: ingredient amount must be > 0 | |
| `FridaImporter` — parse row with all-null nutrient columns | Must not throw; produce zero-value records |
| `FridaImporter` — parse row with missing food group | Must assign a default/unknown group |
| `FridaImporter` — idempotency: import same data twice | Row count must not double |

**Framework:** xUnit + FluentAssertions
**Project path (placeholder):** `tests/Foodess.Core.Tests/`

---

### 2.2 Integration Tests — API Endpoints

**Scope:** Full HTTP stack with `WebApplicationFactory<Program>` and an in-memory or test SQLite DB.

| Endpoint | Happy path | Unhappy paths |
|---|---|---|
| `GET /api/recipes` | Returns list | Empty list → 200 + `[]` |
| `GET /api/recipes/{id}` | Returns recipe | 404 on unknown ID |
| `POST /api/recipes` | Creates recipe, returns 201 | Missing name → 400; servings = 0 → 400 |
| `PUT /api/recipes/{id}` | Updates recipe | Unknown ID → 404 |
| `DELETE /api/recipes/{id}` | Deletes recipe + cascades ingredients | Unknown ID → 404 |
| `GET /api/recipes/{id}/nutrition` | Returns nutrition payload | Empty recipe → empty nutrients list; unknown recipe → 404 |
| `GET /api/foods/search?q=` | Returns matching foods | Empty query → 400 or `[]` (decide + document); no match → `[]` |
| `POST /api/recipes/{id}/ingredients` | Adds ingredient | Unknown food_id → 422; amount = 0 → 400 |

**Framework:** xUnit + `Microsoft.AspNetCore.Mvc.Testing`
**Project path (placeholder):** `tests/Foodess.Api.Tests/`

---

### 2.3 Data Tests — FRIDA Import Validation

**Scope:** Validates that the import pipeline handles real and synthetic FRIDA Excel files correctly.

| Scenario | Expected behaviour |
|---|---|
| Full valid synthetic workbook | All foods, nutrients, food_nutrients written correctly |
| Missing Parameter sheet | Throw `InvalidDataException` with clear message |
| Missing FoodGroup sheet | Throw or assign default group — must not silently corrupt |
| Food row with all nutrient columns = `null` | Insert rows with `value = 0`, flag as missing |
| Food row with nutrient value = `0` (explicit zero) | Stored as 0, not treated as missing |
| Duplicate import (`replace=false`) | Second import skipped or rejected, no duplicates |
| Duplicate import (`replace=true`) | Existing data replaced, row count stable |
| Import log | `frida_import_log` entry written with version + counts |
| Non-existent file path | `FileNotFoundException` |
| Corrupt/non-Excel file | Meaningful exception, not unhandled crash |

**Approach:** Build minimal synthetic `.xlsx` workbooks in test setup code (mirrors the Python `_make_frida_xlsx` helper). Keep a small real FRIDA data subset (5–10 foods) committed under `tests/fixtures/frida-sample/` for smoke tests.

**Project path (placeholder):** `tests/Foodess.Data.Tests/`

---

## 3. Edge Cases — Nutritional Data

These are the highest-risk failure modes given the FRIDA data nature:

| Edge case | Risk | Test approach |
|---|---|---|
| `null` nutrient value in FRIDA row | NullReferenceException in calculator | Unit test: pass `null` value through calculation pipeline |
| `0` nutrient value | Incorrectly treated as missing | Assert `value == 0`, not filtered |
| Missing nutrient entirely (no row) | Nutrient absent from summary | Assert nutrient not present, not that it's zero |
| Very large values (e.g. energy in kJ vs kcal confusion) | Wrong unit stored | Assert unit field is preserved from FRIDA Parameter sheet |
| Nutrient present for some foods, not others | Aggregation skips missing, not zeros | Integration test across mixed-nutrient recipe |
| Fractional gram amounts | Floating-point drift | Assert within tolerance (±0.001) |
| Servings as non-integer (e.g. 2.5) | Integer division truncation | Explicit fractional servings test |

---

## 4. Test Data Approach

### Option A — Builders (recommended for unit + integration tests)
Write C# test-data builder classes (fluent API) for `Food`, `Nutrient`, `Recipe`, and `Ingredient`. This keeps test intent readable and avoids brittle fixture files.

```csharp
var food = new FoodBuilder()
    .WithId(1)
    .WithName("Chicken breast, raw")
    .WithNutrient("Protein", 31.0m)
    .WithNutrient("Fat", 3.6m)
    .Build();
```

### Option B — Fixtures (for FRIDA import tests)
Commit a minimal synthetic Excel fixture (`tests/fixtures/frida-sample.xlsx`) built by a shared factory helper — same pattern as the Python `_make_frida_xlsx`. Regenerate it from code; don't maintain it by hand.

### Option C — Real FRIDA subset (smoke tests only)
A small slice of the real FRIDA dataset (≤10 foods) committed under `tests/fixtures/frida-real-subset/`. Used only for smoke/contract tests, not unit tests. Requires a note about licence.

**Decision:** Use Builders for unit/integration, Fixtures (synthetic) for import tests, real subset for smoke only.

---

## 5. Suggested xUnit Project Structure (placeholder)

```
tests/
  Foodess.Core.Tests/
    Nutrition/
      NutritionCalculatorTests.cs
      NutritionSummaryTests.cs
    Recipes/
      RecipeServiceTests.cs
      IngredientServiceTests.cs
    Builders/
      FoodBuilder.cs
      RecipeBuilder.cs
      NutrientBuilder.cs
  Foodess.Api.Tests/
    RecipeEndpointTests.cs
    FoodSearchTests.cs
    NutritionEndpointTests.cs
    Helpers/
      TestWebAppFactory.cs
  Foodess.Data.Tests/
    FridaImportTests.cs
    FridaImportEdgeCaseTests.cs
    Fixtures/
      FridaWorkbookFactory.cs    ← synthetic xlsx builder
```

> ⚠️ Paths above are placeholders. Update once Mal's scaffold defines the actual solution structure.

---

## 6. CI Considerations

- All three test projects run in CI on every PR
- Import/data tests may need `openpyxl` equivalent (`ClosedXML` or `EPPlus`) — align with whatever Mal uses in the importer
- Use `[Trait("Category", "Integration")]` and `[Trait("Category", "Data")]` xUnit traits to allow selective runs
- Aim for unit tests < 5 s total, integration < 30 s

---

## 7. What the Python Tests Already Cover (Reference)

The existing Python test suite covers the following, which the .NET suite must replicate and extend:

| Python test | Coverage |
|---|---|
| `test_init_db_creates_tables` | Schema: all 7 tables exist |
| `test_init_db_idempotent` | Schema: double-init is safe |
| `test_import_frida_excel` | Import: counts (foods, nutrients, groups, values) |
| `test_import_replace` | Import: idempotency with replace=True |
| `test_import_logs` | Import: log table written |
| `test_import_missing_file` | Import: FileNotFoundError |
| `test_search_foods` | Foods: case-insensitive search |
| `test_calculate_food_nutrition_100g` | Nutrition: exact values at 100 g |
| `test_calculate_food_nutrition_scaled` | Nutrition: linear scaling |
| `test_recipe_nutrition_single_ingredient` | Nutrition: single-ingredient recipe |
| `test_recipe_nutrition_multiple_ingredients` | Nutrition: multi-ingredient aggregation |
| `test_recipe_nutrition_empty_recipe` | Nutrition: empty recipe returns zero weight + no nutrients |
| `test_recipe_nutrition_unknown_recipe` | Nutrition: ValueError on bad ID |
| `test_nutrition_summary` | Nutrition: summary dict with kcal + protein |
| `test_recipe_nutrition_fractional_servings` | Nutrition: fractional servings |
| `test_create_recipe_invalid_servings` | Recipes: 0 and negative servings rejected |
| `test_add_ingredient_invalid_amount` | Ingredients: 0 amount rejected |
| `test_add_ingredient_unknown_food` | Ingredients: unknown food_id rejected |
| `test_delete_recipe_cascades_ingredients` | DB: cascade delete |

**Gaps not covered by Python tests (add in .NET):**
- Null nutrient values in FRIDA data
- Explicit zero nutrient values (should not be filtered)
- Nutrient unit field preservation
- API HTTP contract (status codes, response shape)
- Malformed/corrupt Excel file handling
