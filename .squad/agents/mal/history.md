# Project Context

- **Owner:** Regin Nielsen
- **Project:** foodess — web-based recipe database with detailed nutritional data from frida.fooddata.dk
- **Stack:** .NET 10 / C#, ASP.NET Core, Entity Framework Core, Blazor Server, SQLite
- **Created:** 2026-03-25T13:49:55Z

## Learnings

<!-- Append new learnings below. Each entry is something lasting about the project. -->

### 2026-03-25: Python Domain Analysis & .NET Architecture

**Domain model from Python codebase:**
- **FoodGroup**: Simple ID/Name pairs (maps to FRIDA food categories)
- **Food**: FoodID, Name (Danish), NameEn, FoodGroupId, FridaVersion
- **Nutrient**: ParameterID from FRIDA, Name, NameEn, Unit (g/mg/µg/kJ/kcal), SortOrder
- **FoodNutrient**: Composite key (FoodId, NutrientId), stores value per 100g edible part
- **Recipe**: User-defined, has Servings count for portion calculation
- **RecipeIngredient**: Links Recipe→Food with AmountGrams and optional Note

**Key calculation logic:**
- Nutrition values are scaled: `(amount_g / 100) × nutrient_value`
- Per-serving = total ÷ servings
- Summary extracts macros by searching nutrient names (Danish: Energi, Fedt, Protein, Kulhydrat, Kostfibre, Sukker, Salt)

**FRIDA Excel structure:**
- Sheet "FoodGroup": group definitions
- Sheet "Parameter": nutrient/parameter metadata
- Main data sheet: one row per food, nutrient values in columns keyed by ParameterID

**Architecture decisions made:**
- Layered architecture: Core → Infrastructure → Api/Web/DataImport
- SQLite via EF Core (same as Python, enables data sharing)
- Blazor Server for web UI (best DX for CRUD, no WASM bloat)
- Console tool for FRIDA import (yearly updates, simple to schedule)
